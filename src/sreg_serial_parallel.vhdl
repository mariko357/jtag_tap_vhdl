library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity sreg_serial_parallel is
    generic (
        N : natural := 32;
        -- RESET_VALUE : std_logic_vector(N - 1 downto 0) := (others => '0')
        RESET_VALUE : std_logic_vector
    );
    port (
        nrst  : in std_logic;
        en  : in std_logic;
        clk : in std_logic;
        parallel_en : in std_logic;

        s_in  : in std_logic;
        s_out : out std_logic;

        p_in  : in std_logic_vector(N - 1 downto 0);
        p_out : out std_logic_vector(N - 1 downto 0)
    );
end sreg_serial_parallel;

architecture rtl of sreg_serial_parallel is
    -- This is required because the generic vector is unconstrained and GHDL passes generics by y to z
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
                if parallel_en = '0' then
                    if N = 1 then
                        data(0) <= s_in;
                    else
                        data <= s_in & data(N - 1 downto 1);
                    end if;
                elsif parallel_en = '1' then
                    data <= p_in;
                end if;
            end if;
        elsif falling_edge(clk) then
            if en = '1' and parallel_en /= '1' then
                out_bit <= data(0);
            end if;
        end if;
    end process;

    p_out <= data;
    s_out <= out_bit;
end rtl;
