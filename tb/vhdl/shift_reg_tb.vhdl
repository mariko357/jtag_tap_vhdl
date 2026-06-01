library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.env.all;

entity shift_reg_tb is
end shift_reg_tb;

architecture behavioral of shift_reg_tb is

    constant CLK_PERIOD : time    := 100 ns;
    constant N          : natural := 32;

    signal rst      : std_logic := '1';
    signal clk      : std_logic := '0';
    signal en       : std_logic := '0';
    signal data_in  : std_logic := '0';
    signal data_out : std_logic;

begin

    DUT : entity work.shift_register(rtl)
        generic map (N => N)
        port map (
            nrst     => rst,
            clk      => clk,
            en       => en,
            data_in  => data_in,
            data_out => data_out
        );

    stim : process
        constant PATTERN : std_logic_vector(N - 1 downto 0) := "10101010101010101010101010101010";
        constant ZEROES : std_logic_vector(N - 1 downto 0) := (others => '0');
        constant ONES : std_logic_vector(N - 1 downto 0) := (others => '1');

        procedure shift_in(
            constant data : in std_logic_vector
        ) is
        begin
            en <= '1';
            for i in data'reverse_range loop
                data_in <= data(i);
                clk <= '1';
                wait for CLK_PERIOD / 2;
                clk <= '0';
                wait for CLK_PERIOD / 2;
            end loop;
            en <= '0';
        end procedure;
        
        procedure shift_out_and_compare(
            constant ref : in std_logic_vector
        ) is
            variable res : std_logic_vector(ref'range);
        begin
            en <= '1';
            for i in ref'reverse_range loop
                clk <= '1';
                wait for CLK_PERIOD / 2;
                clk <= '0';
                res(i) := data_out;
                wait for CLK_PERIOD / 2;
            end loop;
            en <= '0';
            assert res = ref
                report "shift out error, expected: " & to_string(ref)
                        & "; got: "
                        & to_string(res)
                severity error;
        end procedure;
    begin
        -- Initial reset
        rst <= '0';
        wait for CLK_PERIOD;
        rst <= '1';
        wait for CLK_PERIOD;

        -- 1. Non-empty reset check
        shift_in(
            data => PATTERN
            );
        rst <= '0';
        wait for CLK_PERIOD;
        rst <= '1';
        wait for CLK_PERIOD;
        assert <<signal DUT.data : std_logic_vector(N-1 downto 0)>> = ZEROES
            report "reset error, DUT.data should be: " & to_string(ZEROES)
                    & "; is: "
                    & to_string(<<signal DUT.data : std_logic_vector(N-1 downto 0)>>)
            severity error;

        -- 2. Check internal buffer after loading
        shift_in(
            data => ZEROES
        );
        assert <<signal DUT.data : std_logic_vector(N-1 downto 0)>> = ZEROES
            report "shift-in error, DUT.data should be: " & to_string(ZEROES)
                    & "; is: "
                    & to_string(<<signal DUT.data : std_logic_vector(N-1 downto 0)>>)
            severity error;

        shift_in(
            data => ONES
        );
        assert <<signal DUT.data : std_logic_vector(N-1 downto 0)>> = ONES
            report "shift-in error, DUT.data should be: " & to_string(ONES)
                    & "; is: "
                    & to_string(<<signal DUT.data : std_logic_vector(N-1 downto 0)>>)
            severity error;

        shift_in(
            data => PATTERN
        );
        assert <<signal DUT.data : std_logic_vector(N-1 downto 0)>> = PATTERN
            report "shift-in error, DUT.data should be: " & to_string(PATTERN)
                    & "; is: "
                    & to_string(<<signal DUT.data : std_logic_vector(N-1 downto 0)>>)
            severity error;

        -- Shift in-out
        shift_in(
            data => PATTERN
        );
        shift_out_and_compare(
            ref => PATTERN
        );

        -- 3. Verify en=0 holds the register (clock ticks must not shift)
        shift_in(data => PATTERN);
        data_in <= '1';
        for i in 0 to N - 1 loop
            clk <= '1';
            wait for CLK_PERIOD / 2;
            clk <= '0';
            wait for CLK_PERIOD / 2;
        end loop;
        assert <<signal DUT.data : std_logic_vector(N-1 downto 0)>> = PATTERN
            report "en=0 hold error, DUT.data should be: " & to_string(PATTERN)
                    & "; is: "
                    & to_string(<<signal DUT.data : std_logic_vector(N-1 downto 0)>>)
            severity error;

        finish;
    end process;

end architecture;
