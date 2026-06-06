import cocotb
from cocotb.triggers import Timer, ReadOnly
from cocotb.types import LogicArray, Logic, Range

from jtag.ir import IR_WIDTH
from jtag.decoder import IrDecoderDUT


def _make(dut) -> IrDecoderDUT:
    return IrDecoderDUT(dut)


def _all_opcodes() -> list[LogicArray]:
    rng = Range(IR_WIDTH - 1, "downto", 0)
    return [LogicArray(i, rng) for i in range(2 ** IR_WIDTH)]


# 8.1.1c/d — exactly one decode target is enabled for every IR code; unassigned
# codes select the default (BYPASS).
@cocotb.test()
async def test_one_hot_enable(dut):
    dec = _make(dut)
    for opcode in _all_opcodes():
        await Timer(1, unit="ns")
        dut.ir.value = opcode
        await ReadOnly()

        expected = dec.expected(opcode)
        for t in dec:
            if t is expected:
                assert t.is_enabled, (f"expected {t.name}_en=1 for IR={opcode}, "
                                      f"got {t.en.value}")
            else:
                assert not t.is_enabled, (f"expected {t.name}_en=0 for IR={opcode}, "
                                          f"got {t.en.value}")


# 8.1.1c/d / 4.4.1c — serial_out follows the selected target's serial input (both
# polarities) and is always driven to a definite value (never 'Z'/'X'/'U').
@cocotb.test()
async def test_serial_out_routing(dut):
    dec = _make(dut)
    for opcode in _all_opcodes():
        dut.ir.value = opcode
        expected = dec.expected(opcode)

        for bit in (0, 1):
            # Drive every input to the opposite value, then set only the selected
            # one — so routing the wrong register's input would be detected.
            for t in dec:
                t.s_in.value = 1 - bit
            expected.s_in.value = bit
            await Timer(1, unit="ns")

            want = Logic(str(bit))
            got = dut.serial_out.value
            assert got == want, (f"IR={opcode}: serial_out={got}, expected {want} "
                                 f"routed from {expected.name}")
            assert got in (Logic("0"), Logic("1")), (
                f"IR={opcode}: serial_out is not a definite value: {got}")
