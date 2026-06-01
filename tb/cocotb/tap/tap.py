from __future__ import annotations

import logging
import cocotb
from cocotb._gpi_triggers import FallingEdge
from cocotb.clock import Clock
from cocotb.triggers import NextTimeStep, ReadOnly, RisingEdge
import itertools

from cocotb.types import LogicArray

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

    async def goto(self, state_from: JTAGState, state_to: JTAGState) -> None:
        """Navigate from current state to target using precomputed TMS sequence."""
        seq, tms = navigate(state_from, state_to)
        if self.state != state_from:
            self.logger.warning("Current state %s does not match expected start state %s for goto()")
        await self.tms_seq(LogicArray(tms))

    async def shift(self, data: LogicArray) -> LogicArray:
        """Shift bits into TDI while in SHIFT_DR/SHIFT_IR, capture TDO.

        Drives TMS=1 on the last bit to exit into Exit1-DR/IR.
        Returns TDO bits captured on each rising edge, same order as input.
        """
        captured = []
        if self.fsm_state != JTAGState.SHIFT_DR or self.fsm_state != JTAGState.SHIFT_IR:
            self.logger.warning("Trying to shift data "
                                "while not in SHIFT_DR/IR: current state is %s", self.state.name)
        shift_out = []
        # Data appears on the falling edge
        for i, bit in enumerate(data):
            # Wait for the signals to settle from the falling edge
            await NextTimeStep()
            self.data_in.value = data
            await RisingEdge(self.clk)
            await ReadOnly()
            self.logger.debug(f"Cycle {i}: data_in={self.data_in}, data_out={self.data_out.value}")
            shift_out.append(self.data_out.value)

        return LogicArray(shift_out)


@cocotb.test()
async def reset_test(dut):
    logger = logging.getLogger("cocotb.tap")

    clock = Clock(dut.tck, 10, unit="us")
    tap = TapDUT(dut, logger)
    clock.start(start_high=False)

    await tap.reset()

    assert tap.state == JTAGState.TEST_LOGIC_RESET, (
        f"expected TEST_LOGIC_RESET after reset, got {tap.state.name}"
    )


# TODO
@cocotb.test()
async def shift_test(dut):
    logger = logging.getLogger("cocotb.tap")

    clock = Clock(dut.tck, 10, unit="us")
    tap = TapDUT(dut, logger)
    clock.start(start_high=False)

    await tap.reset()

    await tap.goto(JTAGState.TEST_LOGIC_RESET, JTAGState.SHIFT_DR)
    assert tap.state == JTAGState.SHIFT_DR, (f"expected SHIFT_DR, got {tap.state.name}")


# 4.5.1
@cocotb.test()
async def high_z_when_not_in_scan(dut):
    logger = logging.getLogger("cocotb.tap")

    clock = Clock(dut.tck, 10, unit="us")
    tap = TapDUT(dut, logger)
    clock.start(start_high=False)

    await tap.reset()

    states = [i for i in JTAGState]

    logger.info(states)
    for state in states:
        await tap.goto(JTAGState.TEST_LOGIC_RESET, state)
        assert tap.state == state, (f"Did not read expected state from DUT: {state}")
        assert (tap.tdo.value == "Z" if state not in [JTAGState.SHIFT_DR, JTAGState.SHIFT_IR] else
        tap.tdo.value != "Z"), (f"Unexpected TDO value in state {state}: {tap.tdo.value}, should be:"
                                f"{"Z" if state not in [JTAGState.SHIFT_DR, JTAGState.SHIFT_IR] else "!Z"}")

        await tap.reset()
