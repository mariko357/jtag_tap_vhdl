library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use ieee.math_real.all;

package jtag_pkg is

    type JTAG_TAP_STATES_ENUM is (
    TEST_LOGIC_RESET,
    RUN_TEST_IDLE,
    SELECT_DR_SCAN,
    CAPTURE_DR,
    SHIFT_DR,
    EXIT1_DR,
    PAUSE_DR,
    EXIT2_DR,
    UPDATE_DR,
    SELECT_IR_SCAN,
    CAPTURE_IR,
    SHIFT_IR,
    EXIT1_IR,
    PAUSE_IR,
    EXIT2_IR,
    UPDATE_IR
);

-- From any state -> Test-Logic-Reset
constant TMS_TO_RESET               : std_logic_vector := "11111";
-- Test-Logic-Reset -> Run-Test/Idle
constant TMS_TLR_TO_RTI             : std_logic_vector := "0";
-- Run-Test/Idle -> Shift-DR
constant TMS_RTI_TO_SHIFT_DR        : std_logic_vector := "100";
-- Run-Test/Idle -> Shift-IR
constant TMS_RTI_TO_SHIFT_IR        : std_logic_vector := "1100";

-- Shift-DR/IR -> Exit1 (last bit, TMS=1 during final shift clock)
-- handled inside shift_bits procedure, not a standalone sequence

-- Exit1-DR/IR -> Update-DR/IR -> Run-Test/Idle
constant TMS_EXIT1_TO_RTI           : std_logic_vector := "10";
-- Exit1-DR/IR -> Update-DR/IR -> Select-DR (start new scan immediately)
constant TMS_EXIT1_TO_SELECT_DR     : std_logic_vector := "111";
-- Exit1-DR/IR -> Update-DR/IR -> Select-DR (start new scan immediately)
constant TMS_EXIT1_TO_SELECT_IR     : std_logic_vector := "1111";
-- Exit1-DR/IR -> Pause-DR/IR
constant TMS_EXIT1_TO_PAUSE         : std_logic_vector := "0";
-- Pause-DR/IR -> Shift-DR/IR (re-enter shift)
constant TMS_PAUSE_TO_SHIFT         : std_logic_vector := "10";
-- Pause-DR/IR -> Exit2 -> Update -> Run-Test/Idle
constant TMS_PAUSE_TO_RTI           : std_logic_vector := "110";
-- Pause-DR/IR -> Exit2 -> Update -> Select-DR (new scan)
constant TMS_PAUSE_TO_SELECT_DR     : std_logic_vector := "111";
-- Update-DR/IR -> Run-Test/Idle
constant TMS_UPDATE_TO_RTI          : std_logic_vector := "0";
-- Update-DR/IR -> Select-DR (chain another scan immediately)
constant TMS_UPDATE_TO_SELECT_DR    : std_logic_vector := "1";
-- Update-DR/IR -> Select-DR -> Select-IR
constant TMS_UPDATE_TO_SELECT_IR    : std_logic_vector := "11";
-- Run-Test/Idle -> idle clocking (stay in RTI)
constant TMS_RTI_IDLE               : std_logic_vector := "0";
-- Select-DR -> Select-IR (missed DR, go to IR instead)
constant TMS_SELECT_DR_TO_SHIFT_IR  : std_logic_vector := "1100";
-- Shift -> Exit1
constant TMS_SHIFT_TO_EXIT1         : std_logic_vector := "1";

-- IR OPCODES

constant IR_WIDTH : NATURAL := 5;

constant IDCODE_DR_WIDTH : NATURAL := 32;

-- IDCODE DR register value (loaded at reset and captured at Capture-DR)
constant IDCODE_RESET_VALUE : std_logic_vector(IDCODE_DR_WIDTH - 1 downto 0) := std_logic_vector(to_unsigned(1337, IDCODE_DR_WIDTH));

-- 7.2.1
constant CAPTURE_IR_VALUE : std_logic_vector(IR_WIDTH - 1 downto 0) := (0 => '1', others => '0');

-- Required (8.2.1)

constant IR_OPCODE_BYPASS : std_logic_vector(IR_WIDTH - 1 downto 0) := (others => '1');

constant IR_OPCODE_IDCODE : std_logic_vector(IR_WIDTH - 1 downto 0) := "11011"; -- 8.13.1F

-- constant IR_OPCODE_SAMPLE

-- constant IR_OPCODE_PRELOAD

-- constant IR_OPCODE_EXTEST

-- Recommended (8.2.1 f)
-- constant IR_OPCODE_INTEST

-- constant IR_OPCODE_RUNBIST

-- Custom codes


    procedure clk_cycle(
        signal clk : out std_logic;
        t : time := 10 us
    );

    procedure jtag_tap_tms_seq(
        seq : in std_logic_vector;
        signal tck : out std_logic;
        signal tms : out std_logic;
        t : time := 10 us
    );

    -- perform reset (5 consecutive edges with tms = 0)
    procedure jtag_tap_reset(
        signal tck : out std_logic;
        signal tms : out std_logic;
        t : time := 10 us
    );

end package;

package body jtag_pkg is

    procedure clk_cycle(
        signal clk : out std_logic;
        t : time := 10 us
    ) is
    begin
        wait for t / 2;
        clk <= '1';
        wait for t / 2;
        clk <= '0';
    end procedure;

    procedure jtag_tap_tms_seq(
        seq : in std_logic_vector;

        signal tck : out std_logic;
        signal tms : out std_logic;

        t : time := 10 us
    ) is
    begin
        vec_loop : for i in seq'range loop
            tms <= seq(i);
            clk_cycle(
                clk => tck,
                t => t
            );
        end loop ; -- vec_loop
    end procedure;

    -- perform reset (5 consecutive edges with tms = 0)
    procedure jtag_tap_reset(
        signal tck : out std_logic;
        signal tms : out std_logic;
        t : time := 10 us
    ) is
    begin
        jtag_tap_tms_seq(
            seq => "11111",
            tck => tck,
            tms => tms
        );
    end procedure;

end package body;