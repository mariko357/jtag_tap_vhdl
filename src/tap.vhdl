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


    signal ir : std_logic_vector(IR_WIDTH - 1 downto 0) := IR_OPCODE_IDCODE;
    signal ir_parallel_mode_enable : std_logic := '0';
    signal ir_sreg_en : std_logic := '0';
    signal ir_sreg_out : std_logic := '0';
    signal ir_sreg_p_out : std_logic_vector(IR_WIDTH - 1 downto 0) := IR_OPCODE_IDCODE;


    signal tdo_sel : std_logic_vector(1 downto 0) := "00";

    signal dr_serial_out : std_logic := 'Z';
    signal dr_parallel_mode_enable : std_logic := '0';
    signal dr_sreg_en : std_logic := '0';

    signal dr_bypass_reg_en : std_logic := '0';
    signal dr_bypass_reg_out : std_logic;

    signal dr_idcode_reg_en : std_logic := '0';
    signal dr_idcode_reg_out : std_logic;

    signal dr_bypass_out_dummy : std_logic_vector(0 downto 0);
    signal dr_idcode_out_dummy : std_logic_vector(IDCODE_DR_WIDTH - 1 downto 0);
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
        parallel_en => ir_parallel_mode_enable,
        s_in => tdi,
        s_out => ir_sreg_out,
        p_in => CAPTURE_IR_VALUE, -- Constant value
        p_out => ir_sreg_p_out
    );


    ir_dec: entity work.ir_decoder
    port map (
        ir => ir,
        serial_out =>  dr_serial_out,

        bypass_en => dr_bypass_reg_en,
        bypass_s_out => dr_bypass_reg_out,

        idcode_en =>  dr_idcode_reg_en,
        idcode_s_out => dr_idcode_reg_out
    );

    dr_bypass_reg : entity work.sreg_serial_parallel
        generic map (
            N => 1,
            RESET_VALUE => "0"
        )
        port map (
            nrst  => nrst,
            en    => dr_bypass_reg_en and dr_sreg_en,
            clk   => tck,
            parallel_en => dr_parallel_mode_enable,

            s_in  => tdi,
            s_out => dr_bypass_reg_out,

            p_in => "0", -- 10.1.1b
            p_out => dr_bypass_out_dummy
        );

    dr_idcode_reg : entity work.sreg_serial_parallel
        generic map (
            N => IDCODE_DR_WIDTH,
            RESET_VALUE => IDCODE_RESET_VALUE
        )
        port map (
            nrst => nrst,
            en => dr_idcode_reg_en and dr_sreg_en,
            clk => tck,
            parallel_en => dr_parallel_mode_enable,

            s_in => tdi,
            s_out => dr_idcode_reg_out,

            p_in => IDCODE_RESET_VALUE,
            p_out => dr_idcode_out_dummy
        );

    -- nrst (rising edge)
    process(tck)
    begin
        if rising_edge(tck) then
            if state = TEST_LOGIC_RESET then
                nrst <= '0';
            else
                nrst <= '1';
            end if;
        end if;
    end process;

    -- ir (falling edge)
    process(tck)
    begin
        if falling_edge(tck) then
            case (state) is
                when TEST_LOGIC_RESET =>
                    ir <= IR_OPCODE_IDCODE;
                when UPDATE_IR =>
                    ir <= ir_sreg_p_out;
                when others =>
                    null;
            end case;
        end if;
    end process;

    -- TDO source select: falling-edge clocked, enable only (no data signals)
    process(tck)
    begin
        if falling_edge(tck) then
            case state is
                when SHIFT_IR => tdo_sel <= "01";
                when SHIFT_DR => tdo_sel <= "10";
                when others   => tdo_sel <= "00";
            end case;
        end if;
    end process;

    -- TDO mux
    tdo <= ir_sreg_out   when tdo_sel = "01" else
            dr_serial_out when tdo_sel = "10" else
            'Z';

    -- combinational FSM
    process (
        all
    )
    begin
        ir_sreg_en <= '0';
        ir_parallel_mode_enable <= '0';

        dr_sreg_en <= '0';
        dr_parallel_mode_enable <= '0';

        case(state) is
            when CAPTURE_DR =>
                dr_sreg_en <= '1';
                dr_parallel_mode_enable <= '1';

            when SHIFT_DR =>
                dr_sreg_en <= '1';

            when CAPTURE_IR =>
                ir_sreg_en <= '1'; -- Allow latching in the data
                ir_parallel_mode_enable <= '1';

            when SHIFT_IR =>
                ir_sreg_en <= '1';

            when others =>
            null;
        end case ;
    end process;

    -- Combinational IR
end rtl ; -- arch