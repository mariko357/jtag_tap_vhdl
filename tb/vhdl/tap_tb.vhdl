library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.env.all;

use work.jtag_pkg.all;

entity tap_tb is
end tap_tb;

architecture behavioral of tap_tb is

    constant CLK_PERIOD : time    := 10 us;
    constant N          : natural := 8;

    signal tck : std_logic := '0';
    signal tms : std_logic := '0';
    signal tdi : std_logic := '0';
    signal tdo : std_logic;

begin

    DUT : entity work.tap(rtl)
        generic map (N => N)
        port map (
            tck => tck,
            tms => tms,
            tdi => tdi,
            tdo => tdo
        );

    stim : process

        constant PATTERN : std_logic_vector(N - 1 downto 0) := "10110100";

        procedure shift_in(constant data : in std_logic_vector) is
        begin
            for i in data'reverse_range loop
                tdi <= data(i);
                clk_cycle(tck, CLK_PERIOD);
            end loop;
            tdi <= '0';
        end procedure;

        procedure shift_out_and_compare(
            constant ref : in std_logic_vector
        ) is
            variable res : std_logic_vector(ref'range);
        begin
            for i in ref'reverse_range loop
                wait for CLK_PERIOD / 2;
                tck <= '1';
                wait for CLK_PERIOD / 2;
                res(i) := tdo;
                tck <= '0';
            end loop;

            assert res = ref
                report "shift out error, expected: " & to_string(ref)
                        & "; got: "
                        & to_string(res)
                severity error;
        end procedure;

    begin
        -- Navigate TLR -> RTI -> SHIFT_DR
        jtag_tap_reset(tck => tck, tms => tms, t => CLK_PERIOD);
        jtag_tap_tms_seq(seq => TMS_TLR_TO_RTI,     tck => tck, tms => tms, t => CLK_PERIOD);
        jtag_tap_tms_seq(seq => TMS_RTI_TO_SHIFT_DR, tck => tck, tms => tms, t => CLK_PERIOD);

        -- Shift PATTERN in via TDI; exits to EXIT1_DR on the last bit
        shift_in(PATTERN);
        shift_out_and_compare(PATTERN);

        -- EXIT1_DR -> RTI
        jtag_tap_tms_seq(seq => TMS_EXIT1_TO_RTI, tck => tck, tms => tms, t => CLK_PERIOD);

        wait for CLK_PERIOD * 5;
        finish;
    end process;

end architecture;
