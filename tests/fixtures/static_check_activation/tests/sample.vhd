--! @file sample.vhd
--! @brief Minimal VHDL-2008 test activation fixture.

library ieee;
  use ieee.std_logic_1164.all;

entity sample_tb is
  port (
    clk_i  : in    std_logic;
    rst_ni : in    std_logic;
    q_o    : out   std_logic
  );
end entity sample_tb;

architecture tb of sample_tb is

begin

  p_reg : process (clk_i) is
  begin

    if rising_edge(clk_i) then
      if (rst_ni = '0') then
        q_o <= '0';
      else
        q_o <= '1'; --! @satisfies SRS-852
      end if;
    end if;

  end process p_reg;

end architecture tb;
