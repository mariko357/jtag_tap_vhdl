from cocotb.types import LogicArray, Range

# Mirror of the IR register constants in src/jtag_pkg.vhdl

IR_WIDTH = 5

_IR_RANGE = Range(IR_WIDTH - 1, "downto", 0)

# Reset value of the IR (7.2)
IR_OPCODE_IDCODE = LogicArray("11011", _IR_RANGE)

# Fixed value loaded into the IR shift register at Capture-IR (7.2.1):
# (1 => '1', 0 => '0', others => '0')
CAPTURE_IR_VALUE = LogicArray("00001", _IR_RANGE)

# Required opcodes (8.2.1)
IR_OPCODE_BYPASS = LogicArray("1" * IR_WIDTH, _IR_RANGE)