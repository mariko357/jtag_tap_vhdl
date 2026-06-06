from __future__ import annotations

import logging
import os
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, ReadOnly, NextTimeStep
from cocotb.types import LogicArray, Range
from jtag.util import randLogicArray


class ShiftRegisterDUT:
    def __init__(self, dut, logger):
        self.dut = dut
        self.clk = dut.clk
        self.nrst = dut.nrst
        self.en = dut.en
        self.data_in = dut.s_in
        self.data_out = dut.s_out
        self.logger = logger
        self.width = dut.N.value.to_unsigned()
        self.reset_value = LogicArray(os.environ["RESET_VALUE"])
        self.data_internal = dut.data

        self.nrst.value = "1"
        self.data_in.value = "0"

    async def reset(self):
        self.nrst.value = 0
        await RisingEdge(self.clk)
        self.nrst.value = 1
        await RisingEdge(self.clk)

    def disable(self):
        self.en.value = 0

    def enable(self):
        self.en.value = 1

    async def shift(self, values: LogicArray):
        ret = []
        values = LogicArray(values._get_array()[::-1])
        for i, val in enumerate(values[::]):
            await NextTimeStep()
            self.data_in.value = val
            await RisingEdge(self.clk)
            await ReadOnly()
            self.logger.debug(f"Cycle {i}: data_in={self.data_in}, data_out={self.data_out.value}")
            ret.append(self.data_out.value)

        return LogicArray(ret[::-1])


async def _reset_test(register: ShiftRegisterDUT):
    register.enable()
    shift = await register.shift(LogicArray(["1" for _ in range(register.width)]))
    assert shift == register.reset_value, (f"Unexpected data in the shift register after reset, "
                                           f"expected: {register.reset_value}, got: {shift}")
    register.logger.info("Reset test passed")


async def _enable_test(register: ShiftRegisterDUT):
    data = register.data_internal.value
    shift_value = randLogicArray(Range(register.width - 1, 'downto', 0))
    shift = await register.shift(shift_value)
    assert register.data_internal.value == data, "Data changed when disabled"
    register.logger.info("Enable test passed")


async def _all_ones(register: ShiftRegisterDUT):
    register.enable()
    shift_in = await register.shift(LogicArray(["1" for _ in range(register.width)]))
    shift_out = await register.shift(LogicArray(["0" for _ in range(register.width)]))
    assert shift_out == LogicArray(["1" for _ in range(register.width)]), "Non-1 data shifted out"


async def _pattern(register: ShiftRegisterDUT):
    register.enable()
    patterns = [randLogicArray(Range(register.width - 1, 'downto', 0)) for _ in range(128)]
    for i in patterns:
        await register.shift(i)
        shift_out = await register.shift(LogicArray(["0" for _ in range(register.width)]))
        assert shift_out == i, f"Pattern Mismatch; Expected: {i}, Actual: {shift_out}"


# IEEE1149.1 4.4.1; 4.5.1
async def _edge_test(register: ShiftRegisterDUT):
    register.enable()

    half = register.width // 2 if register.width > 1 else 1
    alt_pattern = LogicArray(["1", "0"] * half)

    await register.shift(alt_pattern)

    await FallingEdge(register.clk)
    await ReadOnly()
    for i, val in enumerate(alt_pattern):
        previous_data = register.data_internal.value.to_unsigned()
        previous_out = register.data_out.value
        await NextTimeStep()
        register.data_in.value = val
        await RisingEdge(register.clk)
        await ReadOnly()
        expected = (int(val) << (register.width - 1)) | (previous_data >> 1)
        actual = register.data_internal.value.to_unsigned()
        assert actual == expected, f"Data did not shift correctly on cycle {i}: expected {expected:#x}, got {actual:#x}"
        assert previous_out == register.data_out.value, f"Data shifted out on the rising edge on cycle {i}"

        await FallingEdge(register.clk)
        await ReadOnly()
        expected_out = int(val) if register.width == 1 else (previous_data >> 1) & 1
        assert int(register.data_out.value) == expected_out, f"data_out incorrect on cycle {i}: expected {expected_out}, got {register.data_out.value}"