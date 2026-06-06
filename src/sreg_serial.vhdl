library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity sreg_serial is
    generic (
        N : natural := 32;
        RESET_VALUE : std_logic_vector
    );
    port (
        nrst  : in std_logic;
        en  : in std_logic;
        clk : in std_logic;

        s_in  : in std_logic;
        s_out : out std_logic
    );
end sreg_serial;

architecture rtl of sreg_serial is
    constant RST   : std_logic_vector(N - 1 downto 0) := RESET_VALUE;
    signal data    : std_logic_vector(N - 1 downto 0) := RST;
    -- Required because of the driving out on the falling clock edge
    signal out_bit : std_logic := RST(0);
begin

    process (clk, nrst)
    begin
        if nrst = '0' then
            data    <= RST;
            out_bit <= RST(0);

        elsif rising_edge(clk) then
            if en = '1' then
                if N = 1 then
                    data(0) <= s_in;
                else
                    data <= s_in & data(N - 1 downto 1);
                end if;
            end if;

        elsif falling_edge(clk) then
            if en = '1' then
                out_bit <= data(0);
            end if;
        end if;
    end process;

    s_out <= out_bit;
end rtl;
