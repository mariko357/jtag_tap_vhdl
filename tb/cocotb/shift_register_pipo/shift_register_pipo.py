from __future__ import annotations

import logging
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, ReadOnly, NextTimeStep
from cocotb.types import LogicArray, Range
from jtag.util import randint, randLogicArray


class ShiftRegisterPIPODUT:
    def __init__(self, dut, logger):
        self.dut = dut
        self.clk = dut.clk
        self.nrst = dut.nrst
        self.en = dut.en
        self.parallel_en = dut.parallel_en
        self.data_in = dut.s_in
        self.data_out = dut.s_out
        self.p_in = dut.p_in
        self.p_out = dut.p_out
        self.logger = logger
        self.width = dut.N.value.to_unsigned()
        self.data_internal = dut.data

        # also init undef signals
        self.nrst.value = "1"
        self.data_in.value = "0"
        self.parallel_en.value = "0"

    async def reset(self):
        self.nrst.value = 0
        await RisingEdge(self.clk)
        self.nrst.value = 1
        await RisingEdge(self.clk)

    def disable(self):
        self.en.value = 0

    def enable(self):
        self.en.value = 1

    def enable_parallel(self):
        self.parallel_en.value = 1

    def disable_parallel(self):
        self.parallel_en.value = 0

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

@cocotb.test()
async def reset_test(dut):
    logger = logging.getLogger("cocotb.shift_register_pipo")

    clock = Clock(dut.clk, 10, unit="ns")
    register = ShiftRegisterPIPODUT(dut, logger)
    register.disable()
    clock.start(start_high=False)

    await register.reset()
    register.enable()
    shift = await register.shift(LogicArray(["1" for _ in range(register.width)]))

    assert shift == LogicArray(["0" for _ in range(register.width)]), "Non-0 data in the shift register after reset"
    logger.info("Reset test passed")

@cocotb.test()
async def enable_test(dut):
    logger = logging.getLogger("cocotb.shift_register_pipo")

    clock = Clock(dut.clk, 10, unit="ns")
    register = ShiftRegisterPIPODUT(dut, logger)
    register.disable()
    clock.start(start_high=False)

    await register.reset()
    shift = await register.shift(LogicArray(["1" for _ in range(register.width + 1)]))

    assert shift == LogicArray(["0" for _ in range(register.width + 1)]), "Non-0 data shifted out when not enabled"
    logger.info("Enable test passed")

@cocotb.test()
async def all_ones(dut):
    logger = logging.getLogger("cocotb.shift_register_pipo")

    clock = Clock(dut.clk, 10, unit="ns")
    register = ShiftRegisterPIPODUT(dut, logger)
    register.disable()
    clock.start(start_high=False)

    await register.reset()
    register.enable()

    shift_in = await register.shift(LogicArray(["1" for _ in range(register.width)]))
    shift_out = await register.shift(LogicArray(["0" for _ in range(register.width)]))

    assert shift_out == LogicArray(["1" for _ in range(register.width)]), "Non-1 data shifted out"

@cocotb.test()
async def pattern(dut):
    logger = logging.getLogger("cocotb.shift_register_pipo")

    clock = Clock(dut.clk, 10, unit="ns")
    register = ShiftRegisterPIPODUT(dut, logger)
    register.disable()

    clock.start(start_high=False)

    await register.reset()
    register.enable()
    patterns = [randLogicArray(Range(register.width - 1, 'downto', 0)) for _ in range(128)]

    for i in patterns:
        shift_in = await register.shift(i)
        shift_out = await register.shift(LogicArray(["0" for _ in range(register.width)]))
        assert shift_out == i, f"Pattern Mismatch; Expected: {i}, Actual: {shift_out}"

@cocotb.test()
async def shift_in_out_parallel(dut):
    logger = logging.getLogger("cocotb.shift_register_pipo")
    clock = Clock(dut.clk, 10, unit="ns")
    register = ShiftRegisterPIPODUT(dut, logger)
    clock.start(start_high=False)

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
    logger = logging.getLogger("cocotb.shift_register_pipo")
    clock = Clock(dut.clk, 10, unit="ns")
    register = ShiftRegisterPIPODUT(dut, logger)
    clock.start(start_high=False)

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
    logger = logging.getLogger("cocotb.shift_register_pipo")
    clock = Clock(dut.clk, 10, unit="ns")
    register = ShiftRegisterPIPODUT(dut, logger)
    clock.start(start_high=False)

    await register.reset()
    register.enable()

    for _ in range(128):
        pattern = randLogicArray(Range(register.width - 1, 'downto', 0))

        await register.shift(LogicArray(pattern, Range(register.width - 1, 'downto', 0)))
        assert register.p_out.value == pattern, (f"Serial-in parallel-out mismatch: expected"
                                                 f" {pattern}, got {register.p_out.value}")

# IEEE1149.1 4.4.1; 4.5.1
@cocotb.test()
async def edge_test(dut):
    logger = logging.getLogger("cocotb.shift_register_pipo")
    clock = Clock(dut.clk, 10, unit="ns")
    register = ShiftRegisterPIPODUT(dut, logger)
    clock.start(start_high=False)

    await register.reset()
    register.enable()

    half = register.width // 2 if register.width > 1 else 1
    alt_pattern = LogicArray(["1", "0"] * half)

    # Prefill the register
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
