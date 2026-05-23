library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use ieee.math_real.all;

use work.jtag_pkg.all;

entity tap_fsm is
  port (
    tck : in std_logic;
    tms : in std_logic;

    fsm_state : out JTAG_TAP_STATES_ENUM
  ) ;
end tap_fsm;

architecture rtl of tap_fsm is
    signal next_state : JTAG_TAP_STATES_ENUM := TEST_LOGIC_RESET;
begin

    -- Latch in the new state
    process (tck)
    begin
        if(rising_edge(tck)) then
            fsm_state <= next_state;
        end if;
    end process;

    -- State process
    process (tms, fsm_state)
    begin
        next_state <= fsm_state;
        case fsm_state is
            when TEST_LOGIC_RESET =>
                next_state <= RUN_TEST_IDLE when tms = '0' else TEST_LOGIC_RESET;
            when RUN_TEST_IDLE =>
                next_state <= RUN_TEST_IDLE when tms = '0' else SELECT_DR_SCAN;
            when SELECT_DR_SCAN =>
                next_state <= CAPTURE_DR when tms = '0' else SELECT_IR_SCAN;
            when CAPTURE_DR =>
                next_state <= SHIFT_DR when tms = '0' else EXIT1_DR;
            when SHIFT_DR =>
                next_state <= SHIFT_DR when tms = '0' else EXIT1_DR;
            when EXIT1_DR =>
                next_state <= PAUSE_DR when tms = '0' else UPDATE_DR;
            when PAUSE_DR =>
                next_state <= PAUSE_DR when tms = '0' else EXIT2_DR;
            when EXIT2_DR =>
                next_state <= SHIFT_DR when tms = '0' else UPDATE_DR;
            when UPDATE_DR =>
                next_state <= RUN_TEST_IDLE when tms = '0' else SELECT_DR_SCAN;
            when SELECT_IR_SCAN =>
                next_state <= CAPTURE_IR when tms = '0' else TEST_LOGIC_RESET;
            when CAPTURE_IR =>
                next_state <= SHIFT_IR when tms = '0' else EXIT1_IR;
            when SHIFT_IR =>
                next_state <= SHIFT_IR when tms = '0' else EXIT1_IR;
            when EXIT1_IR =>
                next_state <= PAUSE_IR when tms = '0' else UPDATE_IR;
            when PAUSE_IR =>
                next_state <= PAUSE_IR when tms = '0' else EXIT2_IR;
            when EXIT2_IR =>
                next_state <= SHIFT_IR when tms = '0' else UPDATE_IR;
            when UPDATE_IR =>
                next_state <= RUN_TEST_IDLE when tms = '0' else SELECT_IR_SCAN;

        end case;
    end process;

end rtl ; -- rtl