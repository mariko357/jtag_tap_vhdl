from __future__ import annotations

import logging
import itertools
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, NextTimeStep, ReadOnly, RisingEdge
from cocotb.types import LogicArray, Range

from jtag.states import JTAGState
from jtag.nav import navigate
from jtag.util import randint, randLogicArray
from jtag.ir import IR_WIDTH, IR_OPCODE_IDCODE, IR_OPCODE_BYPASS, CAPTURE_IR_VALUE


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

    async def goto(self, state_from: JTAGState, state_to: JTAGState) -> list[JTAGState]:
        """Navigate from current state to target using precomputed TMS sequence."""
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


@cocotb.test()
async def test_all_paths(dut):
    logger = logging.getLogger("cocotb.tap")

    clock = Clock(dut.tck, 10, unit="us")
    tap = TapDUT(dut, logger)
    clock.start(start_high=False)

    await tap.reset()

    paths = list(itertools.product(JTAGState, JTAGState))
    for state_from, state_to in paths:
        path, tms = navigate(state_from, state_to)

        await tap.reset()
        _, initial_tms = navigate(JTAGState.TEST_LOGIC_RESET, state_from)
        await tap.tms_seq(LogicArray(initial_tms))
        assert tap.state == state_from, f"Could not navigate to initial state{state_from}"

        dut_path = await tap.tms_seq(LogicArray(tms))
        assert tap.state == state_to, f"Could not navigate to state {state_to}"

        assert dut_path == path[1:], (
            f"Failed navigating from {state_from.name} to {state_to.name}, "
            f"Unexpected path: {dut_path} != {path[1:]}"
        )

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


@cocotb.test()
async def shift_test(dut):
    # TODO: after adding the DR registers
    return
    logger = logging.getLogger("cocotb.tap")

    clock = Clock(dut.tck, 10, unit="us")
    tap = TapDUT(dut, logger)
    clock.start(start_high=False)

    await tap.reset()

    await tap.goto(JTAGState.TEST_LOGIC_RESET, JTAGState.SHIFT_DR)
    assert tap.state == JTAGState.SHIFT_DR, (f"expected SHIFT_DR, got {tap.state.name}")

    for _ in range(128):
        pattern = randLogicArray(Range(31, "downto", 0))
        _ = await tap.shift(pattern)
        shift_out = await tap.shift(LogicArray(["0"] * 32))
        assert shift_out == pattern, (f"Shifted-in and shifted-out patterns do not match:"
                                      f" expected {pattern}, got {shift_out}")

    await tap.goto(tap.state, JTAGState.SHIFT_IR)
    assert tap.state == JTAGState.SHIFT_IR, (f"expected SHIFT_IR, got {tap.state.name}")

    for _ in range(128):
        pattern = randLogicArray(Range(31, "downto", 0))
        _ = await tap.shift(pattern)
        shift_out = await tap.shift(LogicArray(["0"] * 32))
        assert shift_out == pattern, (f"Shifted-in and shifted-out patterns do not match:"
                                      f" expected {pattern}, got {shift_out}")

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

# 7.2
@cocotb.test()
async def test_ir_after_reset(dut):
    logger = logging.getLogger("cocotb.tap")

    clock = Clock(dut.tck, 10, unit="us")
    tap = TapDUT(dut, logger)
    clock.start(start_high=False)

    await tap.reset()
    assert tap.state == JTAGState.TEST_LOGIC_RESET, (f"expected TEST_LOGIC_RESET after reset, got {tap.state.name}")
    assert tap.ir.value == IR_OPCODE_IDCODE, (f"expect IDCODE after reset, got {tap.ir.value}")


@cocotb.test()
async def test_ir_sreg_after_capture(dut):
    logger = logging.getLogger("cocotb.tap")

    clock = Clock(dut.tck, 10, unit="us")
    tap = TapDUT(dut, logger)
    clock.start(start_high=False)

    await tap.reset()
    await tap.goto(JTAGState.TEST_LOGIC_RESET, JTAGState.CAPTURE_IR)
    await tap.goto(JTAGState.CAPTURE_IR, JTAGState.RUN_TEST_IDLE)
    assert tap.ir.value == CAPTURE_IR_VALUE, (f"expect capture value in IR after Capture-IR, got {tap.ir.value}")
#     TODO: shift out

@cocotb.test()
async def test_ir_shift_in_out(dut):
    logger = logging.getLogger("cocotb.tap")
    clock = Clock(dut.tck, 10, unit="us")

    tap = TapDUT(dut, logger)
    clock.start(start_high=False)

    await tap.reset()
    path = await tap.goto(JTAGState.TEST_LOGIC_RESET, JTAGState.SHIFT_IR)
    shift_out = await tap.shift(LogicArray("0" * IR_WIDTH))
    assert shift_out == CAPTURE_IR_VALUE, (f"expect capture value in IR after shift, got {shift_out}")

# 8.13 — IDCODE is selected after reset; Capture-DR loads it and Shift-DR clocks it out LSB-first.
@cocotb.test()
async def test_idcode_shift_out(dut):
    logger = logging.getLogger("cocotb.tap")
    clock = Clock(dut.tck, 10, unit="us")

    tap = TapDUT(dut, logger)
    clock.start(start_high=False)

    # IDCODE register value (mirror of RESET_VALUE for dr_idcode_reg in src/tap.vhdl)
    IDCODE = LogicArray(1337, Range(31, "downto", 0))

    await tap.reset()
    # After reset the IR holds IDCODE, so the DR path selects the IDCODE register.
    await NextTimeStep()
    assert tap.ir.value == IR_OPCODE_IDCODE, (f"expected IDCODE in IR after reset, got {tap.ir.value}")
    assert tap.state == JTAGState.TEST_LOGIC_RESET, (f"expected TEST_LOGIC_RESET after reset, got {tap.state.name}")

    # Capture-DR loads the IDCODE into the DR shift register; Shift-DR clocks it out.
    await tap.goto(JTAGState.TEST_LOGIC_RESET, JTAGState.SHIFT_DR)
    await NextTimeStep()
    assert tap.state == JTAGState.SHIFT_DR, (f"expected SHIFT_DR, got {tap.state.name}")

    value = await tap.shift(LogicArray(["0"] * 32))

    assert value == IDCODE, (f"expected IDCODE {IDCODE}, "
                             f"got {value}")

