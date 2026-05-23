library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use ieee.math_real.all;
use std.env.all;

use work.jtag_pkg.all;

entity fsm_tb is
end fsm_tb;

architecture behavioral of fsm_tb is

    signal tck       : std_logic;
    signal tms       : std_logic;
    signal fsm_state : JTAG_TAP_STATES_ENUM;

begin

    DUT: entity work.tap_fsm(rtl)
        port map (
            tck       => tck,
            tms       => tms,
            fsm_state => fsm_state
        );

    clk_proc: process
    begin
        tms <= '0';

        jtag_tap_reset(
            tck => tck,
            tms => tms
        );

        jtag_tap_tms_seq(
            seq => TMS_TLR_TO_RTI,
            tck => tck,
            tms => tms
        );

        jtag_tap_tms_seq(
            seq => TMS_RTI_TO_SHIFT_IR,
            tck => tck,
            tms => tms
        );
        
        jtag_tap_tms_seq(
            seq => TMS_SHIFT_TO_EXIT1,
            tck => tck,
            tms => tms
        );

        jtag_tap_tms_seq(
            seq => TMS_EXIT1_TO_RTI,
            tck => tck,
            tms => tms
        );

        wait for 50 us;
        finish;
    end process;

end architecture;