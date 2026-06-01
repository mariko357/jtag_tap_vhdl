library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use ieee.math_real.all;

entity shift_register is
    generic (
        N : natural := 32
    );
    port (
        nrst : in std_logic;
        clk : in std_logic;
        en : in std_logic;
        data_in : in std_logic;
        data_out : out std_logic
    ) ;
end shift_register;

architecture rtl of shift_register is

    signal data : std_logic_vector(N - 1 downto 0) := (others => '0');
    -- Required because of the driving out on the falling clock edge
    signal out_bit : std_logic := '0';
begin

    process (clk, nrst)
    begin
        if nrst = '0' then
            data <= (others => '0');
            out_bit <= '0';

        elsif rising_edge(clk) then
            if en = '1' then
                if N = 1 then
                    data(0) <= data_in;
                else
                    data <= data_in & data(N - 1 downto 1);
                end if;
            end if;

        elsif falling_edge(clk) then
            if en = '1' then
                out_bit <= data(0);
            end if;
        end if;
    end process;

    data_out <= out_bit;
end rtl ; -- rtl