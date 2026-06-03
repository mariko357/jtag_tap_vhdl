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

    signal ir : std_logic_vector(IR_WIDTH - 1 downto 0) := IR_IDCODE;
    signal ir_sreg_mode_parallel : std_logic := '0';
    signal ir_sreg_en : std_logic := '0';
    signal ir_sreg_out : std_logic := '0';
    signal ir_sreg_p_out : std_logic_vector(IR_WIDTH - 1 downto 0) := IR_IDCODE;

    signal bypass_reg_en : std_logic := '0';
    signal bypass_reg_out : std_logic;
begin

    fsm : entity work.tap_fsm
    port map (
        tck => tck,
        tms => tms,
        fsm_state => state
    );

    ir_sreg : entity work.sreg_serial_parallel
    generic map (
        N => IR_WIDTH,
        RESET_VALUE => CAPTURE_IR_VALUE
    )
    port map (
        nrst => nrst,
        en => ir_sreg_en,
        clk => tck,
        parallel_en => ir_sreg_mode_parallel,
        s_in => tdi,
        s_out => ir_sreg_out,
        p_in => CAPTURE_IR_VALUE, -- Constant value
        p_out => ir_sreg_p_out
    );
    bypass_reg : entity work.sreg_serial
        generic map (
            N => 1
        )
        port map (
            nrst  => nrst,
            en    => bypass_reg_en,
            clk   => tck,
            s_in  => tdi,
            s_out => bypass_reg_out
        );

    process(
        tck
    )
    begin
        if rising_edge(tck) then
            if state = TEST_LOGIC_RESET then
                ir <= IR_IDCODE;
                nrst <= '0';
            else 
                nrst <= '1';
                if state = UPDATE_IR then
                    ir <= ir_sreg_p_out;
                end if;
            end if;
        end if;
    end process;

    process (
        state
    )
    begin
        bypass_reg_en <= '0';
        tdo <= 'Z';
        ir_sreg_en <= '0';
        ir_sreg_mode_parallel <= '0';

        case(state) is
            when SHIFT_DR =>
                tdo <= '0'; -- To pass the high-Z test

            when CAPTURE_IR =>
                ir_sreg_en <= '1'; -- Allow latching in the data
                ir_sreg_mode_parallel <= '1';

            when SHIFT_IR =>
                ir_sreg_en <= '1';
                tdo <= ir_sreg_out;

            when others =>
            null;
        end case ;
    end process;
end rtl ; -- arch