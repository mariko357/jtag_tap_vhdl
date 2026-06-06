from __future__ import annotations

import logging
import cocotb
from cocotb.clock import Clock
from jtag.shift_register_base import (ShiftRegisterDUT, _reset_test, _enable_test, _all_ones,
                                      _pattern, _edge_test, _enable_mid_stream_test, _async_reset_test)


def _make(dut):
    logging.getLogger("cocotb.shift_register").info(dut.N.value)
    clock = Clock(dut.clk, 10, unit="ns")
    register = ShiftRegisterDUT(dut, logging.getLogger("cocotb.shift_register"))
    register.disable()
    clock.start(start_high=False)
    logging.getLogger("cocotb.shift_register").info(f"{dut.N.value}")
    return register


@cocotb.test()
async def reset_test(dut):
    register = _make(dut)
    await register.reset()
    await _reset_test(register)


@cocotb.test()
async def enable_test(dut):
    register = _make(dut)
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
async def mid_stream_en_test(dut):
    register = _make(dut)
    await register.reset()
    register.enable()

    await _enable_mid_stream_test(register)

@cocotb.test()
async def async_reset_test(dut):
    register = _make(dut)
    await _async_reset_test(register)