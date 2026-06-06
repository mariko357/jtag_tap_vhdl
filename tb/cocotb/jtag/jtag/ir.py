from typing import ClassVar
from cocotb.types import LogicArray, Range

# Mirror of the IR/DR register constants in src/jtag_pkg.vhdl

IR_WIDTH = 5
IDCODE_DR_WIDTH = 32

_IR_RANGE = Range(IR_WIDTH - 1, "downto", 0)

class IROpcode:
    IDCODE: ClassVar[LogicArray] = LogicArray("11011", _IR_RANGE)
    BYPASS: ClassVar[LogicArray] = LogicArray("1" * IR_WIDTH, _IR_RANGE)

    def __iter__(self):
        return iter([self.IDCODE, self.BYPASS])

# Fixed value loaded into the IR shift register at Capture-IR (7.2.1):
# (1 => '1', 0 => '0', others => '0')
CAPTURE_IR_VALUE = LogicArray("00001", _IR_RANGE)

# IDCODE DR register value (loaded at reset and captured at Capture-DR)
IDCODE_RESET_VALUE = LogicArray(1337, Range(IDCODE_DR_WIDTH - 1, "downto", 0))


