from __future__ import annotations

import logging
import itertools
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import NextTimeStep, RisingEdge, FallingEdge, ReadOnly
from cocotb.types import LogicArray, Range, Logic

from jtag.states import JTAGState
from jtag.nav import navigate
from jtag.util import randLogicArray
from jtag.ir import (IR_WIDTH, IDCODE_DR_WIDTH, IROpcode,
                     CAPTURE_IR_VALUE, IDCODE_RESET_VALUE)

from jtag.tap_base import TapDUT

def _make(dut) -> TapDUT:
    clock = Clock(dut.tck, 10, unit="ns")
    tap = TapDUT(dut, logging.getLogger("cocotb.TAP"))
    clock.start(start_high=False)
    return tap

@cocotb.test()
async def test_all_paths(dut):
    tap = _make(dut)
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
    tap = _make(dut)
    await tap.reset()

    assert tap.state == JTAGState.TEST_LOGIC_RESET, (
        f"expected TEST_LOGIC_RESET after reset, got {tap.state.name}"
    )


# 4.5.1
@cocotb.test()
async def high_z_when_not_in_scan(dut):
    tap = _make(dut)
    await tap.reset()

    states = [i for i in JTAGState]

    tap.logger.info(states)
    for state in states:
        await tap.goto(state, JTAGState.TEST_LOGIC_RESET)
        await ReadOnly()
        assert tap.state == state, (f"Did not read expected state from DUT: {state}")
        assert (tap.tdo.value == "Z" if state not in [JTAGState.SHIFT_DR, JTAGState.SHIFT_IR] else
        tap.tdo.value != "Z"), (f"Unexpected TDO value in state {state}: {tap.tdo.value}, should be:"
                                f"{"Z" if state not in [JTAGState.SHIFT_DR, JTAGState.SHIFT_IR] else "!Z"}")

        await tap.reset()

# 7.2
@cocotb.test()
async def test_ir_after_reset(dut):
    tap = _make(dut)
    await tap.reset()
    assert tap.state == JTAGState.TEST_LOGIC_RESET, (f"expected TEST_LOGIC_RESET after reset, got {tap.state.name}")
    assert tap.ir.value == IROpcode.IDCODE, (f"expect IDCODE after reset, got {tap.ir.value}")

@cocotb.test()
async def test_ir_sreg_after_capture(dut):
    tap = _make(dut)
    await tap.reset()
    await tap.goto(JTAGState.CAPTURE_IR)
    await tap.goto(JTAGState.RUN_TEST_IDLE)
    assert tap.ir.value == CAPTURE_IR_VALUE, (f"expect capture value in IR after Capture-IR, got {tap.ir.value}")
    await tap.goto(JTAGState.CAPTURE_IR)
    await tap.goto(JTAGState.SHIFT_IR)
    shift_out = await tap.shift(LogicArray("0" * IR_WIDTH))
    assert shift_out == CAPTURE_IR_VALUE, (f"expect capture value in IR after Capture-IR, got {shift_out}")

@cocotb.test()
async def test_ir_latch_edge(dut):
    tap = _make(dut)
    await tap.reset()
    await tap.goto(JTAGState.SHIFT_IR)
    _ = await tap.shift(IROpcode.BYPASS)
    await tap.goto(JTAGState.UPDATE_IR)
    assert tap.ir.value == IROpcode.IDCODE, f"expect IDCODE after reset, got {tap.ir.value}"
    await FallingEdge(tap.tck)
    await ReadOnly()
    assert tap.ir.value == IROpcode.BYPASS, (f"expect new IR value after UPDATE_IR, got {tap.ir.value}")

@cocotb.test()
async def test_ir_shift_in_out(dut):
    tap = _make(dut)
    await tap.reset()
    path = await tap.goto(JTAGState.SHIFT_IR, JTAGState.TEST_LOGIC_RESET)
    shift_out = await tap.shift(LogicArray("0" * IR_WIDTH))
    assert shift_out == CAPTURE_IR_VALUE, (f"expect capture value in IR after shift, got {shift_out}")

# 8.13 — IDCODE is selected after reset; Capture-DR loads it and Shift-DR clocks it out LSB-first.
@cocotb.test()
async def test_idcode_shift_out(dut):
    tap = _make(dut)

    IDCODE = IDCODE_RESET_VALUE

    await tap.reset()
    await NextTimeStep()
    # After reset the IR holds IDCODE, so the DR path selects the IDCODE register.
    assert tap.ir.value == IROpcode.IDCODE, (f"expected IDCODE in IR after reset, got {tap.ir.value}")
    assert tap.state == JTAGState.TEST_LOGIC_RESET, (f"expected TEST_LOGIC_RESET after reset, got {tap.state.name}")

    await NextTimeStep()
    # Capture-DR loads the IDCODE into the DR shift register; Shift-DR clocks it out.
    for i in range(3):
        await tap.goto(JTAGState.SHIFT_DR)
        await NextTimeStep()
        assert tap.state == JTAGState.SHIFT_DR, (f"expected SHIFT_DR, got {tap.state.name}")

        value = await tap.shift(LogicArray(["0"] * IDCODE_DR_WIDTH))

        assert value == IDCODE, (f"expected IDCODE {IDCODE}, "
                                 f"got {value}")
        await tap.goto(JTAGState.RUN_TEST_IDLE)

# 10.1.1b - Test the value of the bypass DR after capture
@cocotb.test()
async def test_bypass_capture(dut):
    tap = _make(dut)
    await tap.reset()
    await tap.load_ir(IROpcode.BYPASS)
    await tap.goto(JTAGState.SHIFT_DR)
    shift_out = await tap.shift(LogicArray("1" * 8))
    assert shift_out[0] == Logic("0"), (f"First bit after capture-DR is not 0, "
                                        f"got {shift_out[0]}, full sequence: {shift_out}")

#10.0.1a
@cocotb.test()
async def test_bypass_len(dut):
    tap = _make(dut)
    await tap.reset()
    await tap.load_ir(IROpcode.BYPASS)
    await tap.goto(JTAGState.SHIFT_DR)
    shift_out = await tap.shift(LogicArray("1" * 8))
    idx = -1
    try:
        # 1st one from the end
        idx = list(shift_out)[::-1].index("1")
    except ValueError:
        assert (f"Did not find '1' in shift_out, expected bypass length of 1, got {shift_out}")
    assert idx == 1, (f"Bypass register len is non-1 "
                                                f"expected len: 1, got {shift_out.index(Logic('1'))},"
                                                f" full sequence: {shift_out}")

#8.1.1d
@cocotb.test()
async def test_unknown_ir(dut):
    tap = _make(dut)
    await tap.reset()
    all_opcodes = [LogicArray(i, Range(IR_WIDTH - 1, "downto", 0)) for i in range(0, 2 ** IR_WIDTH)]
    for opcode in all_opcodes:
        if opcode in IROpcode():
            tap.logger.info(f"Skipping IR opcode: {opcode}, in {IROpcode()}")
            continue
        await tap.load_ir(opcode)
        await tap.goto(JTAGState.RUN_TEST_IDLE)

        for reg in tap.dr:
            if reg.ir_opcode == IROpcode.BYPASS:
                assert reg.is_selected == True, (f"Expected BYPASS DR to be enabled for unknown IR opcode {opcode}, "
                                              f"got {reg.is_selected}")
            else:
                assert reg.is_selected == False, (f"Expected non-BYPASS DR to be disabled for unknown IR opcode {opcode}, "
                                               f"got reg: {reg.ir_opcode}")

@cocotb.test()
async def test_dr_pause(dut):
    """IR shift register is not disturbed by TDI toggling in Pause-IR."""
    tap = _make(dut)
    await tap.reset()

    dr_range = Range(tap.dr.idcode.width - 1, 'downto', 0)

    test_pattern_full = randLogicArray(dr_range)
    half = tap.dr.bypass.width // 2
    bits = list(test_pattern_full)
    test_pattern_h = bits[:half]
    test_pattern_l = bits[half:]

    await tap.goto(JTAGState.SHIFT_DR)
    part1 = await tap.shift(LogicArray(test_pattern_l), exit=True)
    await tap.goto(JTAGState.PAUSE_DR)
    await tap.tms_seq(LogicArray("0" * 64))
    await tap.goto(JTAGState.SHIFT_DR)
    part2 = await tap.shift(LogicArray(test_pattern_h), exit=False)
    part3 = await tap.shift(randLogicArray(dr_range), exit=True)

    assert part3 == test_pattern_full, (f"Expected {test_pattern_full}, "
                                                       f"got {part3}")
    await tap.reset()

    await tap.goto(JTAGState.SHIFT_DR)
    part1 = await tap.shift(LogicArray(test_pattern_l), exit=True)
    await tap.goto(JTAGState.PAUSE_DR)
    await tap.tms_seq(LogicArray("0" * 64))
    await tap.goto(JTAGState.SHIFT_DR)
    part2 = await tap.shift(LogicArray(test_pattern_h), exit=True)

    assert LogicArray(list(part2) + list(part1)) == IDCODE_RESET_VALUE, (f"Expected {IDCODE_RESET_VALUE}, "
                                        f"got {LogicArray(list(part2) + list(part1))}")


@cocotb.test()
async def test_ir_pause(dut):
    """IR shift register is not disturbed by TDI toggling in Pause-IR."""
    tap = _make(dut)
    await tap.reset()

    test_pattern_full = randLogicArray(Range(IR_WIDTH - 1, "downto", 0))
    half = IR_WIDTH // 2
    bits = list(test_pattern_full)
    test_pattern_h = bits[:half]
    test_pattern_l = bits[half:]

    await tap.goto(JTAGState.SHIFT_IR)
    part1 = await tap.shift(LogicArray(test_pattern_l), exit=True)
    await tap.goto(JTAGState.PAUSE_IR)
    await tap.tms_seq(LogicArray("0" * 32))
    await tap.goto(JTAGState.SHIFT_IR)
    part2 = await tap.shift(LogicArray(test_pattern_h), exit=False)

    part3 = await tap.shift(randLogicArray(Range(IR_WIDTH - 1, "downto", 0)), exit=True)

    assert part3 == test_pattern_full, (f"Expected {test_pattern_full}, "
                                                       f"got {part3}")

@cocotb.test()
async def test_tdo_timing(dut):
    tap = _make(dut)
    await tap.reset()

    await tap.goto(JTAGState.CAPTURE_DR)
    # Have to do it maually, since goto handles this for us
    tap.tms.value = "0"
    await RisingEdge(tap.tck)
    await ReadOnly()
    assert tap.state == JTAGState.SHIFT_DR, f"Expected {JTAGState.SHIFT_DR}, got {tap.state}"
    assert tap.tdo.value == "Z", f"Expected Z, got {tap.tdo.value}"
    await FallingEdge(tap.tck)
    await ReadOnly()
    assert tap.tdo.value != "Z", f"Expected !Z, got {tap.tdo.value}"

    await tap.goto(JTAGState.CAPTURE_IR)
    # Have to do it maually, since goto handles this for us
    tap.tms.value = "0"
    await RisingEdge(tap.tck)
    await ReadOnly()
    assert tap.state == JTAGState.SHIFT_IR, f"Expected {JTAGState.SHIFT_IR}, got {tap.state}"
    assert tap.tdo.value == "Z", f"Expected Z, got {tap.tdo.value}"
    await FallingEdge(tap.tck)
    await ReadOnly()
    assert tap.tdo.value != "Z", f"Expected !Z, got {tap.tdo.value}"
