from __future__ import annotations

import logging
from cocotb.triggers import FallingEdge, NextTimeStep, ReadOnly, RisingEdge
from cocotb.types import LogicArray, Range

from jtag.states import JTAGState
from jtag.nav import navigate


class TapDUT:
    def __init__(self, dut, logger: logging.Logger):
        self.dut = dut
        self.tck = dut.tck
        self.tms = dut.tms
        self.tdi = dut.tdi
        self.tdo = dut.tdo
        self.fsm_state = dut.fsm.fsm_state

        self.ir = dut.ir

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
        """Navigate from current state to target using precomputed TMS sequence."""
        if state_from is None:
            state_from = JTAGState(self.state.value)
        seq, tms = navigate(state_from, state_to)
        if self.state != state_from:
            self.logger.warning(f"Current state {self.state.name}"
                                f" does not match expected start state {state_from.name} for goto()")
        return await self.tms_seq(LogicArray(tms))

    async def shift(self, data: LogicArray) -> LogicArray:
        """Shift bits into TDI while in SHIFT_DR/SHIFT_IR, capture TDO.

        Drives TMS=1 on the last bit to exit into Exit1-DR/IR.
        Returns TDO bits captured on each rising edge, same order as input.
        """
        captured = []
        if self.state not in [JTAGState.SHIFT_DR, JTAGState.SHIFT_IR]:
            self.logger.warning("Trying to shift data "
                                "while not in SHIFT_DR/IR: current state is %s", self.state.name)
        shift_out = []
        # Data appears on the falling edge
        for i, bit in enumerate(data._get_array()[::-1]):
            self.tdi.value = bit
            await RisingEdge(self.tck)
            await NextTimeStep()
            shift_out.append(self.tdo.value)

        return LogicArray(shift_out[::-1])

    async def load_ir(self, ir_value: LogicArray) -> None:
        """Load instruction register with given value."""
        assert len(ir_value) == len(self.ir), \
            (f"IR value length {len(ir_value)} does not match IR width {len(self.ir)}")
        await self.goto(JTAGState.SHIFT_IR)
        await self.shift(ir_value)
        await self.goto(JTAGState.UPDATE_IR)