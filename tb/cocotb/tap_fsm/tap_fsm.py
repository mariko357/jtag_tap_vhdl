from __future__ import annotations

import logging
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import NextTimeStep, ReadOnly, RisingEdge
import itertools

from jtag.states import JTAGState
from jtag.nav import navigate

class TapFsmDUT:
    def __init__(self, dut, logger):
        self.dut = dut
        self.tck = dut.tck
        self.tms = dut.tms
        self.fsm_state = dut.fsm_state
        self.logger = logger

        self.tms.value = 0

    @property
    def state(self) -> JTAGState:
        return JTAGState(int(self.fsm_state.value))

    async def tms_seq(self, seq: str) -> list[JTAGState]:
        """Drive TMS bits (left-to-right as written) with one TCK pulse each.

        Matches jtag_tap_tms_seq from jtag_pkg: iterates seq'range (MSB first).
        Returns states observed after each rising edge.
        """
        states = []
        for bit in seq:
            await NextTimeStep()
            self.tms.value = int(bit)
            await RisingEdge(self.tck)
            await ReadOnly()
            s = self.state
            self.logger.debug("TMS=%s -> %s", bit, s.name)
            states.append(s)
        return states

    async def reset(self) -> None:
        """Drive 5 TMS=1 pulses — reaches TEST_LOGIC_RESET from any state."""
        await self.tms_seq("11111")


@cocotb.test()
async def reset_test(dut):
    """5 consecutive TMS=1 clocks reach TEST_LOGIC_RESET from any state."""
    logger = logging.getLogger("cocotb.tap_fsm")

    clock = Clock(dut.tck, 10, unit="us")
    fsm = TapFsmDUT(dut, logger)
    clock.start(start_high=False)

    await fsm.reset()

    assert fsm.state == JTAGState.TEST_LOGIC_RESET, (
        f"expected TEST_LOGIC_RESET after reset, got {fsm.state.name}"
    )

@cocotb.test()
async def test_all_paths(dut):
    """Mirror of fsm_tb.vhdl: TLR → RTI → SHIFT_IR → EXIT1_IR → RTI."""
    logger = logging.getLogger("cocotb.tap_fsm")

    clock = Clock(dut.tck, 10, unit="us")
    fsm = TapFsmDUT(dut, logger)
    clock.start(start_high=False)

    await fsm.reset()

    paths = list(itertools.product(JTAGState, JTAGState))
    for state_from, state_to in paths:
        path, tms = navigate(state_from, state_to)

        await fsm.reset()
        _, initial_tms = navigate(JTAGState.TEST_LOGIC_RESET, state_from)
        await fsm.tms_seq(initial_tms)
        assert fsm.state == state_from, f"Could not navigate to initial state{state_from}"

        dut_path = await fsm.tms_seq(tms)
        assert fsm.state == state_to, f"Could not navigate to state {state_to}"

        assert dut_path == path[1:], (
            f"Failed navigating from {state_from.name} to {state_to.name}, "
            f"Unexpected path: {dut_path} != {path[1:]}"
        )