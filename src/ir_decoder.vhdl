library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use ieee.math_real.all;

use work.jtag_pkg.all;

entity ir_decoder is
    port (
        ir: in std_logic_vector(IR_WIDTH - 1 downto 0);

        bypass_en : out std_logic;
        bypass_s_out: in std_logic;

        idcode_en : out std_logic;
        idcode_s_out : in std_logic;

        serial_out: out std_logic
    ) ;
end ir_decoder;

architecture rtl of ir_decoder is

begin

    process(
        all
    )
    begin
        bypass_en <= '0';
        idcode_en <= '0';

        serial_out <= 'Z';
        case(ir) is
            when IR_OPCODE_BYPASS =>
                bypass_en <= '1';
                serial_out <= bypass_s_out;

            when IR_OPCODE_IDCODE =>
                idcode_en <= '1';
                serial_out <= idcode_s_out;
            
            when others =>
                bypass_en <= '1';
                serial_out <= bypass_s_out;
        end case;
    end process;

end rtl ; --rtl 