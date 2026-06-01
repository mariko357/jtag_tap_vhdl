from __future__ import annotations

import logging
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, ReadOnly, NextTimeStep
from cocotb.types import LogicArray, Range
import random

class ShiftRegisterDUT:
    def __init__(self, dut, logger):
        self.dut = dut
        self.clk = dut.clk
        self.nrst = dut.nrst
        self.en = dut.en
        self.data_in = dut.data_in
        self.data_out = dut.data_out
        self.logger = logger
        self.width = dut.N.value.to_unsigned()

        # also init undef signals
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
        self.logger.info(f"Width: {self.width}")
        for i, val in enumerate(values):
            await NextTimeStep()
            self.data_in.value = val
            await RisingEdge(self.clk)
            await ReadOnly()
            self.logger.debug(f"Cycle {i}: data_in={self.data_in}, data_out={self.data_out.value}")
            ret.append(self.data_out.value)
        return LogicArray(ret)

@cocotb.test()
async def reset_test(dut):
    logger = logging.getLogger("cocotb.shift_register")

    clock = Clock(dut.clk, 10, unit="ns")
    register = ShiftRegisterDUT(dut, logger)
    register.disable()
    clock.start(start_high=False)

    await register.reset()
    register.enable()
    shift = await register.shift(LogicArray(["1" for _ in range(register.width)]))

    assert shift == LogicArray(["0" for _ in range(register.width)]), "Non-0 data in the shift register after reset"
    logger.info("Reset test passed")

@cocotb.test()
async def enable_test(dut):
    logger = logging.getLogger("cocotb.shift_register")

    clock = Clock(dut.clk, 10, unit="ns")
    register = ShiftRegisterDUT(dut, logger)
    register.disable()
    clock.start(start_high=False)

    await register.reset()
    shift = await register.shift(LogicArray(["1" for _ in range(register.width + 1)]))

    assert shift == LogicArray(["0" for _ in range(register.width + 1)]), "Non-0 data shifted out when not enabled"
    logger.info("Enable test passed")

@cocotb.test()
async def all_ones(dut):
    logger = logging.getLogger("cocotb.shift_register")

    clock = Clock(dut.clk, 10, unit="ns")
    register = ShiftRegisterDUT(dut, logger)
    register.disable()
    clock.start(start_high=False)

    await register.reset()
    register.enable()

    shift_in = await register.shift(LogicArray(["1" for _ in range(register.width)]))
    shift_out = await register.shift(LogicArray(["0" for _ in range(register.width)]))

    assert shift_out == LogicArray(["1" for _ in range(register.width)]), "Non-1 data shifted out"

@cocotb.test()
async def pattern(dut):
    logger = logging.getLogger("cocotb.shift_register")

    clock = Clock(dut.clk, 10, unit="ns")
    register = ShiftRegisterDUT(dut, logger)
    register.disable()

    rng = random.Random(1337)
    max = (1 << register.width) - 1
    min = (1 << (register.width - 1))

    clock.start(start_high=False)

    await register.reset()
    register.enable()
    patterns = [LogicArray(rng.randint(min, max), Range(register.width - 1, 'downto', 0))]

    for i in patterns:
        shift_in = await register.shift(i)
        shift_out = await register.shift(LogicArray(["0" for _ in range(register.width)]))
        assert shift_out == i, f"Pattern Mismatch; Expected: {i}, Actual: {shift_out}"
