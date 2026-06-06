from cocotb.types import LogicArray, Logic, Range

from jtag.ir import IROpcode, IDCODE_RESET_VALUE


class DrBase:
    def __init__(self, dut, hdl_instance, ir_opcode: LogicArray):
        self._dut = dut
        self.ir_opcode = ir_opcode
        self.width = hdl_instance.N.value.to_unsigned()
        self.mapped_ports: dict = {}

    @property
    def is_selected(self) -> bool:
        return Logic(self.mapped_ports['sel'].value) == Logic('1')

    @property
    def is_enabled(self) -> bool:
        return self.is_selected and Logic(self._dut.dr_sreg_en.value) == Logic('1')

    @property
    def data(self) -> LogicArray:
        """Current parallel output (content) of the register, without shifting."""
        return self.mapped_ports['p_out'].value


class BypassDR(DrBase):
    def __init__(self, dut):
        super().__init__(dut, dut.dr_bypass_reg, IROpcode.BYPASS)
        self.mapped_ports = {
            'sel':         dut.dr_bypass_reg_en,
            's_out':       dut.dr_bypass_reg_out,
            's_in':        dut.tdi,
            'parallel_en': dut.dr_parallel_mode_enable,
            'p_out':       dut.dr_bypass_out_dummy,
        }
        # Value the register holds after Capture-DR (10.1.1b).
        self.capture_value = LogicArray("0", Range(0, "downto", 0))


class IdcodeDR(DrBase):
    def __init__(self, dut):
        super().__init__(dut, dut.dr_idcode_reg, IROpcode.IDCODE)
        self.mapped_ports = {
            'sel':         dut.dr_idcode_reg_en,
            's_out':       dut.dr_idcode_reg_out,
            's_in':        dut.tdi,
            'parallel_en': dut.dr_parallel_mode_enable,
            'p_out':       dut.dr_idcode_out_dummy,
        }
        # Value the register holds after Capture-DR.
        self.capture_value = IDCODE_RESET_VALUE


class DRdut:
    """Top-level aggregator for all data registers in the TAP."""

    def __init__(self, dut):
        self.bypass = BypassDR(dut)
        self.idcode = IdcodeDR(dut)
        self._all: list[DrBase] = [self.bypass, self.idcode]

    def __iter__(self):
        return iter(self._all)

    @property
    def selected(self) -> DrBase | None:
        for dr in self._all:
            if dr.is_selected:
                return dr
        return None

    @property
    def enabled(self) -> DrBase | None:
        for dr in self._all:
            if dr.is_enabled:
                return dr
        return None
