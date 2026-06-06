from __future__ import annotations

import logging
from cocotb.triggers import FallingEdge, NextTimeStep, ReadOnly, RisingEdge
from cocotb.types import LogicArray, Range

from jtag.states import JTAGState
from jtag.nav import navigate
from jtag.dr import DRdut


class TapDUT:
    def __init__(self, dut, logger: logging.Logger):
        self.dut = dut
        self.tck = dut.tck
        self.tms = dut.tms
        self.tdi = dut.tdi
        self.tdo = dut.tdo
        self.fsm_state = dut.fsm.fsm_state

        self.ir = dut.ir
        self.dr = DRdut(dut)

        self.logger = logger

        self.tms.value = 0
        self.tdi.value = 0

    @property
    def state(self) -> JTAGState:
        return JTAGState(int(self.fsm_state.value))

    async def tms_seq(self, seq: LogicArray) -> list[JTAGState]:
        """Drive TMS bits (left-to-right) with one TCK pulse each."""
        states = []
        for bit in seq:
            await FallingEdge(self.tck)
            self.tms.value = int(bit)
            await RisingEdge(self.tck)
            await NextTimeStep()
            s = self.state
            self.logger.debug("TMS=%s -> %s", bit, s.name)
            states.append(s)

        return states

    async def reset(self) -> None:
        """Drive 5 TMS=1 pulses — reaches TEST_LOGIC_RESET from any state."""
        await self.tms_seq(LogicArray("11111"))

    async def goto(self, state_to: JTAGState, state_from: None | JTAGState = None) -> list[JTAGState]:
        """Navigate from current state to target using the computed shortest-path TMS sequence."""
        if state_from is None:
            state_from = JTAGState(self.state.value)
        if state_from == state_to:
            return []
        seq, tms = navigate(state_from, state_to)
        if self.state != state_from:
            self.logger.warning(f"Current state {self.state.name}"
                                f" does not match expected start state {state_from.name} for goto()")
        return await self.tms_seq(LogicArray(tms))

    async def shift(self, data: LogicArray, exit: bool = False) -> LogicArray:
        """Shift bits into TDI while in SHIFT_DR/SHIFT_IR, capture TDO.

        When ``exit`` is True, drives TMS=1 on the last bit so the final shift
        and the SHIFT->EXIT1 transition happen on the same TCK edge. This is
        required for writes (e.g. loading the IR) because the shift register is
        only enabled while the FSM is in SHIFT_DR/SHIFT_IR; exiting on a
        separate edge would clock in one extra stray TDI bit (off-by-one in the
        latched register value).

        Note: with ``exit`` True the FSM leaves SHIFT on the final edge, so the
        last captured bit is not a clean shifted-out value; callers using
        ``exit`` for writes discard it. Leave ``exit`` False (default) when the
        shifted-out data matters.
        Returns TDO bits captured on each rising edge, same order as input.
        """
        if self.state not in [JTAGState.SHIFT_DR, JTAGState.SHIFT_IR]:
            self.logger.warning("Trying to shift data "
                                "while not in SHIFT_DR/IR: current state is %s", self.state.name)
        shift_out = []
        array = list(data)[::-1]
        last_index = len(array) - 1
        # DUT samples TDI on the rising edge; TDO is re-registered on the falling edge.
        for i, bit in enumerate(array):
            self.tdi.value = bit
            if exit and i == last_index:
                # Exit SHIFT on the final bit so no extra shift occurs.
                self.tms.value = 1
            await RisingEdge(self.tck)
            # TDO was re-registered on the previous falling edge and has been
            # stable for half a clock; sample it in the read-only phase so we
            # never race a testbench-driven signal. On the exit edge the TDO
            # source select is still latched (it only clears on the next falling
            # edge), so TDO is valid here; the caller discards this last sample
            # when exit=True.
            await ReadOnly()
            shift_out.append(self.tdo.value)
            # Leave the read-only phase before the next iteration writes TDI.
            await NextTimeStep()

        return LogicArray(shift_out[::-1])

    async def load_ir(self, ir_value: LogicArray) -> None:
        """Load instruction register with given value."""
        assert len(ir_value) == len(self.ir), \
            (f"IR value length {len(ir_value)} does not match IR width {len(self.ir)}")
        initial_state = self.state
        states = await self.goto(JTAGState.SHIFT_IR)
        assert self.state == JTAGState.SHIFT_IR, \
            (f"Failed to navigate to SHIFT_IR, current state: {self.state.name}, "
             f"initial state: {initial_state.name}, "
             f"sequence: {states}")
        await self.shift(ir_value, exit=True)
        await self.goto(JTAGState.UPDATE_IR)
