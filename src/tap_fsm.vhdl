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
                if tms = '0' then next_state <= RUN_TEST_IDLE; else next_state <= TEST_LOGIC_RESET; end if;
            when RUN_TEST_IDLE =>
                if tms = '0' then next_state <= RUN_TEST_IDLE; else next_state <= SELECT_DR_SCAN; end if;
            when SELECT_DR_SCAN =>
                if tms = '0' then next_state <= CAPTURE_DR; else next_state <= SELECT_IR_SCAN; end if;
            when CAPTURE_DR =>
                if tms = '0' then next_state <= SHIFT_DR; else next_state <= EXIT1_DR; end if;
            when SHIFT_DR =>
                if tms = '0' then next_state <= SHIFT_DR; else next_state <= EXIT1_DR; end if;
            when EXIT1_DR =>
                if tms = '0' then next_state <= PAUSE_DR; else next_state <= UPDATE_DR; end if;
            when PAUSE_DR =>
                if tms = '0' then next_state <= PAUSE_DR; else next_state <= EXIT2_DR; end if;
            when EXIT2_DR =>
                if tms = '0' then next_state <= SHIFT_DR; else next_state <= UPDATE_DR; end if;
            when UPDATE_DR =>
                if tms = '0' then next_state <= RUN_TEST_IDLE; else next_state <= SELECT_DR_SCAN; end if;
            when SELECT_IR_SCAN =>
                if tms = '0' then next_state <= CAPTURE_IR; else next_state <= TEST_LOGIC_RESET; end if;
            when CAPTURE_IR =>
                if tms = '0' then next_state <= SHIFT_IR; else next_state <= EXIT1_IR; end if;
            when SHIFT_IR =>
                if tms = '0' then next_state <= SHIFT_IR; else next_state <= EXIT1_IR; end if;
            when EXIT1_IR =>
                if tms = '0' then next_state <= PAUSE_IR; else next_state <= UPDATE_IR; end if;
            when PAUSE_IR =>
                if tms = '0' then next_state <= PAUSE_IR; else next_state <= EXIT2_IR; end if;
            when EXIT2_IR =>
                if tms = '0' then next_state <= SHIFT_IR; else next_state <= UPDATE_IR; end if;
            when UPDATE_IR =>
                if tms = '0' then next_state <= RUN_TEST_IDLE; else next_state <= SELECT_DR_SCAN; end if;

        end case;
    end process;

end rtl ; -- rtl