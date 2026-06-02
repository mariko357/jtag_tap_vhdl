library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use ieee.math_real.all;

use work.jtag_pkg.all;


entity tap is
    generic(
        N : NATURAL := 32
    );
    port (
        tck : in std_logic;
        tms : in std_logic;
        tdi : in std_logic;
        
        tdo : out std_logic
    ) ;
end tap;

architecture rtl of tap is
    signal nrst : std_logic := '1';
    signal state : JTAG_TAP_STATES_ENUM;

    signal bypass_reg_en : std_logic := '0';
    signal bypass_reg_out : std_logic;
begin

    fsm : entity work.tap_fsm
    port map (
        tck => tck,
        tms => tms,
        fsm_state => state
    );

    bypass_reg : entity work.sreg_serial
        generic map (
            N => 1
        )
        port map (
            nrst  => nrst,
            en    => bypass_reg_en,
            s_clk => tck,
            s_in  => tdi,
            s_out => bypass_reg_out
        );

    process (
        state, bypass_reg_out, tdi
    )
    begin
        bypass_reg_en <= '0';
        tdo <= 'Z';
        nrst <= '1';

        case(state) is
            when TEST_LOGIC_RESET =>
                nrst <= '0';
            when SHIFT_DR | SHIFT_IR =>
                tdo <= '0'; -- To pass the high-Z test
            when others =>
            null;
        end case ;
    end process;
end rtl ; -- arch