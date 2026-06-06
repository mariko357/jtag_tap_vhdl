from cocotb.types import LogicArray, Logic

from jtag.ir import IROpcode


class DecodeTarget:
    """One instruction-selected sink of the IR decoder.

    Mirrors ``DrBase`` in ``dr.py``: each target carries the IR opcode that
    selects it, its enable output, and the serial input that must be routed to
    ``serial_out`` when the target is selected. Add a target here when a new
    instruction/register lands and the test sweeps it automatically.
    """

    def __init__(self, name, en, s_in, opcode: LogicArray | None = None,
                 is_default: bool = False):
        self.name = name
        self.en = en                # decoder enable output for this target
        self.s_in = s_in            # decoder serial input from this target's register
        self.opcode = opcode        # IR code that explicitly selects it (or None)
        self.is_default = is_default  # selected for any otherwise-unassigned code

    @property
    def is_enabled(self) -> bool:
        return Logic(self.en.value) == Logic('1')

    def selects(self, ir: LogicArray) -> bool:
        return self.opcode is not None and LogicArray(ir) == self.opcode


class IrDecoderDUT:
    """Flexible model of ``ir_decoder`` — a registry of decode targets, in the
    same spirit as ``DRdut`` in ``dr.py``."""

    def __init__(self, dut):
        self.dut = dut
        self.ir = dut.ir
        self.serial_out = dut.serial_out
        self.targets: list[DecodeTarget] = [
            DecodeTarget("idcode", dut.idcode_en, dut.idcode_s_out,
                         opcode=IROpcode.IDCODE),
            DecodeTarget("bypass", dut.bypass_en, dut.bypass_s_out,
                         opcode=IROpcode.BYPASS, is_default=True),
        ]
        if len(self.targets) != len(set(self.targets)):
            raise AssertionError("duplicate targets")

    def __iter__(self):
        return iter(self.targets)

    def expected(self, ir: LogicArray) -> DecodeTarget:
        """The target the decoder should select for a given IR value.

        Explicit opcode matches win; everything else falls through to the
        default target (BYPASS, per rule 8.1.1 d)."""
        for t in self.targets:
            if t.selects(ir):
                return t
        for t in self.targets:
            if t.is_default:
                return t
        raise AssertionError("no default decode target defined")
