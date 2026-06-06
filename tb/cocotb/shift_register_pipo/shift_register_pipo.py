from __future__ import annotations

import logging
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, ReadOnly, NextTimeStep
from cocotb.types import LogicArray, Range
from jtag.shift_register_base import (ShiftRegisterDUT, _reset_test,
                                      _all_ones, _pattern, _edge_test, _enable_mid_stream_test, _async_reset_test)
from jtag.util import randLogicArray


class ShiftRegisterPIPODUT(ShiftRegisterDUT):
    def __init__(self, dut, logger):
        super().__init__(dut, logger)
        self.parallel_en = dut.parallel_en
        self.p_in = dut.p_in
        self.p_out = dut.p_out
        self.parallel_en.value = "0"

    def enable_parallel(self):
        self.parallel_en.value = 1

    def disable_parallel(self):
        self.parallel_en.value = 0

async def _enable_test(register: ShiftRegisterPIPODUT):
    data = register.data_internal.value
    shift_value = randLogicArray(Range(register.width - 1, 'downto', 0))
    shift = await register.shift(shift_value)
    assert register.data_internal.value == data, "Data changed when disabled"

    await NextTimeStep()
    register.enable_parallel()
    register.p_in.value = randLogicArray(Range(register.width - 1, 'downto', 0))
    await RisingEdge(register.clk)
    await NextTimeStep()
    assert register.data_internal.value == data, "Data changed when disabled"

    register.logger.info("Enable test passed")

async def _parallel_load_shift_out_test(register: ShiftRegisterPIPODUT):
    initial_value = register.data_out.value
    register.enable_parallel()
    pattern = await register.shift(randLogicArray(Range(register.width - 1, 'downto', 0)))
    assert pattern == LogicArray([initial_value] * register.width), "Pattern mismatch"

def _make(dut):
    clock = Clock(dut.clk, 10, unit="ns")
    register = ShiftRegisterPIPODUT(dut, logging.getLogger("cocotb.shift_register_pipo"))
    register.disable()
    clock.start(start_high=False)
    return register


@cocotb.test()
async def reset_test(dut):
    register = _make(dut)
    register.enable()
    await register.shift(LogicArray(["0"] * register.width))
    await NextTimeStep()
    register.disable()
    await register.reset()
    await NextTimeStep()
    await _reset_test(register)


@cocotb.test()
async def enable_test(dut):
    register = _make(dut)
    register.disable()
    await register.reset()
    await _enable_test(register)


@cocotb.test()
async def all_ones(dut):
    register = _make(dut)
    await register.reset()
    await _all_ones(register)


@cocotb.test()
async def pattern(dut):
    register = _make(dut)
    await register.reset()
    await _pattern(register)


@cocotb.test()
async def edge_test(dut):
    register = _make(dut)
    await register.reset()
    await _edge_test(register)


@cocotb.test()
async def shift_in_out_parallel(dut):
    register = _make(dut)
    await register.reset()
    register.enable()
    register.enable_parallel()

    for i in range(128):
        pattern = randLogicArray(Range(register.width - 1, 'downto', 0))
        register.p_in.value = pattern
        await RisingEdge(register.clk)
        await ReadOnly()
        assert register.p_out.value == pattern, f"Parallel output mismatch: expected {pattern}, got {register.p_out.value}"
        await NextTimeStep()


@cocotb.test()
async def parallel_in_serial_out(dut):
    register = _make(dut)
    await register.reset()
    register.enable()

    for _ in range(128):
        pattern = randLogicArray(Range(register.width - 1, 'downto', 0))
        register.p_in.value = pattern
        register.enable_parallel()
        await RisingEdge(register.clk)
        await NextTimeStep()
        register.disable_parallel()
        shift_out = await register.shift(LogicArray(["0"] * register.width))
        assert shift_out == pattern, f"Parallel-in serial-out mismatch: expected {pattern}, got {shift_out}"
        await NextTimeStep()


@cocotb.test()
async def serial_in_parallel_out(dut):
    register = _make(dut)
    await register.reset()
    register.enable()

    for _ in range(128):
        pattern = randLogicArray(Range(register.width - 1, 'downto', 0))
        await register.shift(LogicArray(pattern, Range(register.width - 1, 'downto', 0)))
        assert register.p_out.value == pattern, (f"Serial-in parallel-out mismatch: expected"
                                                 f" {pattern}, got {register.p_out.value}")

@cocotb.test()
async def parallel_shift_out_test(dut):
    register = _make(dut)
    await register.reset()
    register.enable()

    await _parallel_load_shift_out_test(register)

@cocotb.test()
async def mid_stream_en_test(dut):
    register = _make(dut)
    await register.reset()
    register.enable()

    await _enable_mid_stream_test(register)

@cocotb.test()
async def async_reset_test(dut):
    register = _make(dut)
    await _async_reset_test(register)