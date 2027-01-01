/**
 * @file fixture_vhdl.vhd
 * @brief Comprehensive VHDL-2008 fixture covering all 12 VHDL construct tags.
 * @details Exercises case-insensitive VHDL keyword blocks, character literals, tick attributes, and Doxygen/satisfies comments.
 */

-- Standard IEEE and STD libraries
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;

--! @brief Primary counter types and arithmetic subprograms.
--! @satisfies SRS-853, SRS-854
package fixture_vhdl_pkg is
  --! @brief Default counter bit width.
  constant C_DEFAULT_WIDTH : positive := 8;
  --! @brief Minimum counter bit width.
  constant C_MIN_WIDTH : positive := 4;
  --! @brief Maximum counter bit width.
  constant C_MAX_WIDTH : positive := 32;
  --! @brief Default reset value.
  constant C_RESET_VAL : natural := 0;
  --! @brief Default increment step.
  constant C_STEP_VAL : positive := 1;

  --! @brief Counter FSM operating state enumeration.
  type fsm_state_t is (
    ST_IDLE,
    ST_RUN,
    ST_DONE
  );

  --! @brief Bus operation kind enumeration.
  type bus_op_t is (
    OP_NOP,
    OP_READ,
    OP_WRITE
  );

  --! @brief Error status code enumeration.
  type err_code_t is (
    ERR_NONE,
    ERR_OVERFLOW,
    ERR_TIMEOUT
  );

  --! @brief Priority level enumeration.
  type prio_lvl_t is (
    PRIO_LOW,
    PRIO_MED,
    PRIO_HIGH
  );

  --! @brief Clock gating mode enumeration.
  type clk_mode_t is (
    CLK_FREE,
    CLK_GATED
  );

  --! @brief Packed counter status record.
  type counter_status_t is record
    active : std_logic;
    full   : std_logic;
  end record counter_status_t;

  --! @brief Bus request payload record.
  type bus_req_t is record
    valid : std_logic;
    op    : bus_op_t;
  end record bus_req_t;

  --! @brief Bus response payload record.
  type bus_resp_t is record
    ready : std_logic;
    err   : err_code_t;
  end record bus_resp_t;

  --! @brief FIFO pointer state record.
  type fifo_ptr_t is record
    wr_en : std_logic;
    rd_en : std_logic;
  end record fifo_ptr_t;

  --! @brief CRC accumulator state record.
  type crc_state_t is record
    init : std_logic;
    done : std_logic;
  end record crc_state_t;

  --! @brief Byte vector subtype alias.
  subtype byte_vec_t is std_logic_vector(7 downto 0);
  --! @brief Half-word vector subtype alias.
  subtype half_vec_t is std_logic_vector(15 downto 0);
  --! @brief Word vector subtype alias.
  subtype word_vec_t is std_logic_vector(31 downto 0);
  --! @brief Nibble vector subtype alias.
  subtype nibble_vec_t is std_logic_vector(3 downto 0);
  --! @brief Flag vector subtype alias.
  subtype flag_vec_t is std_logic_vector(1 downto 0);

  --! @brief Computes saturated unsigned increment.
  --! @param[in] cur_i Current unsigned value.
  --! @return Saturated incremented unsigned value.
  --! @satisfies SRS-854
  function sat_increment(cur_i : unsigned) return unsigned;

  --! @brief Computes saturated unsigned decrement.
  --! @param[in] cur_i Current unsigned value.
  --! @return Saturated decremented unsigned value.
  function sat_decrement(cur_i : unsigned) return unsigned;

  --! @brief Returns true when unsigned input equals zero.
  --! @param[in] cur_i Input unsigned vector.
  --! @return Boolean equality with zero.
  function is_zero_u(cur_i : unsigned) return boolean;

  --! @brief Clamps an unsigned value to the upper bound.
  --! @param[in] cur_i Input unsigned vector.
  --! @return Clamped unsigned value.
  function clamp_byte(cur_i : unsigned) return unsigned;

  --! @brief Resets an unsigned accumulator variable to zero.
  --! @param[out] acc_o Cleared unsigned accumulator.
  procedure clear_accum(variable acc_o : out unsigned);
end package fixture_vhdl_pkg;

--! @brief Package body implementing fixture_vhdl_pkg subprograms.
--! @satisfies SRS-854
package body fixture_vhdl_pkg is
  function sat_increment(cur_i : unsigned) return unsigned is
    constant C_MAX : unsigned(cur_i'range) := (others => '1');
  begin
    if cur_i = C_MAX then
      return C_MAX;
    end if;
    return cur_i + C_STEP_VAL;
  end function sat_increment;

  function sat_decrement(cur_i : unsigned) return unsigned is
    constant C_ZERO : unsigned(cur_i'range) := (others => '0');
  begin
    if cur_i = C_ZERO then
      return C_ZERO;
    end if;
    return cur_i - C_STEP_VAL;
  end function sat_decrement;

  function is_zero_u(cur_i : unsigned) return boolean is
    constant C_ZERO : unsigned(cur_i'range) := (others => '0');
  begin
    return cur_i = C_ZERO;
  end function is_zero_u;

  function clamp_byte(cur_i : unsigned) return unsigned is
    constant C_MAX : unsigned(cur_i'range) := (others => '1');
  begin
    if cur_i > C_MAX then
      return C_MAX;
    end if;
    return cur_i;
  end function clamp_byte;

  procedure clear_accum(variable acc_o : out unsigned) is
  begin
    acc_o := (acc_o'range => '0');
  end procedure clear_accum;
end package body fixture_vhdl_pkg;

--! @brief Auxiliary math constants package.
package vhdl_math_pkg is
  constant C_MATH_BIAS : natural := 1;
end package vhdl_math_pkg;

--! @brief Auxiliary FIFO constants package.
package vhdl_fifo_pkg is
  constant C_FIFO_DEPTH : positive := 16;
end package vhdl_fifo_pkg;

--! @brief Auxiliary CRC constants package.
package vhdl_crc_pkg is
  constant C_CRC_SEED : natural := 255;
end package vhdl_crc_pkg;

--! @brief Auxiliary configuration constants package.
package vhdl_cfg_pkg is
  constant C_CFG_REV : positive := 1;
end package vhdl_cfg_pkg;

library ieee;
use ieee.std_logic_1164.all;

--! @brief Single-bit pass-through stage entity.
entity child_stage is
  port (
    d_i : in  std_logic;
    q_o : out std_logic
  );
end entity child_stage;

--! @brief RTL architecture for child_stage.
architecture rtl_child of child_stage is
begin
  p_child : process (d_i) is
  begin
    q_o <= d_i;
  end process p_child;
end architecture rtl_child;

library ieee;
use ieee.std_logic_1164.all;

--! @brief Pass-through buffer entity.
entity pass_vhdl is
  port (
    a_i : in  std_logic;
    y_o : out std_logic
  );
end entity pass_vhdl;

--! @brief RTL architecture for pass_vhdl.
architecture rtl_pass of pass_vhdl is
begin
  p_pass : process (a_i) is
  begin
    y_o <= a_i;
  end process p_pass;
end architecture rtl_pass;

library ieee;
use ieee.std_logic_1164.all;

--! @brief Inverter entity.
entity inv_vhdl is
  port (
    a_i : in  std_logic;
    y_o : out std_logic
  );
end entity inv_vhdl;

--! @brief RTL architecture for inv_vhdl.
architecture rtl_inv of inv_vhdl is
begin
  p_inv : process (a_i) is
  begin
    y_o <= not a_i;
  end process p_inv;
end architecture rtl_inv;

library ieee;
use ieee.std_logic_1164.all;

--! @brief Two-input AND gate entity.
entity and_vhdl is
  port (
    a_i : in  std_logic;
    b_i : in  std_logic;
    y_o : out std_logic
  );
end entity and_vhdl;

--! @brief RTL architecture for and_vhdl.
architecture rtl_and of and_vhdl is
begin
  p_and : process (a_i, b_i) is
  begin
    y_o <= a_i and b_i;
  end process p_and;
end architecture rtl_and;

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.fixture_vhdl_pkg.all;

/**
 * @brief Parameterized saturating counter entity in VHDL-2008.
 * @details Resets count_o to zero when rst_ni is '0' and saturates at all-ones when en_i is '1'.
 * @param[in] G_WIDTH Counter bit width (positive integer).
 * @param[in] clk_i Rising-edge system clock.
 * @param[in] rst_ni Active-low synchronous reset.
 * @param[in] en_i Count enable strobe.
 * @param[out] count_o Registered counter output vector.
 * @satisfies SRS-853, SRS-854
 */
entity fixture_vhdl is
  generic (
    G_WIDTH : positive := C_DEFAULT_WIDTH --!< Counter bit width generic.
  );
  port (
    clk_i   : in  std_logic;                                --!< Rising-edge clock input.
    rst_ni  : in  std_logic;                                --!< Active-low synchronous reset.
    en_i    : in  std_logic;                                --!< Count enable signal.
    count_o : out std_logic_vector(G_WIDTH - 1 downto 0)    /**< Registered counter output. */
  );
end entity fixture_vhdl;

--! @brief RTL architecture for fixture_vhdl.
--! @satisfies SRS-853, SRS-854
architecture rtl_main of fixture_vhdl is
  component child_stage is
    port (
      d_i : in  std_logic;
      q_o : out std_logic
    );
  end component child_stage;

  component pass_vhdl is
    port (
      a_i : in  std_logic;
      y_o : out std_logic
    );
  end component pass_vhdl;

  component inv_vhdl is
    port (
      a_i : in  std_logic;
      y_o : out std_logic
    );
  end component inv_vhdl;

  signal count_r : unsigned(G_WIDTH - 1 downto 0) := (others => '0'); --!< Internal counter register.
  signal mode_r  : fsm_state_t := ST_IDLE;
  signal stage_q : std_logic;
  signal pass_q  : std_logic;
  signal inv_q   : std_logic;
begin
  u_stage : child_stage
    port map (
      d_i => en_i,
      q_o => stage_q
    );

  u_pass : pass_vhdl
    port map (
      a_i => stage_q,
      y_o => pass_q
    );

  u_inv : inv_vhdl
    port map (
      a_i => rst_ni,
      y_o => inv_q
    );

  --! @brief Synchronous counter update process using tick attributes and char literals.
  --! @satisfies SRS-853
  p_counter : process (clk_i) is
    variable v_tmp : unsigned(G_WIDTH - 1 downto 0);
  begin
    if clk_i'event and clk_i = '1' then
      if rst_ni = '0' or inv_q = '1' then
        clear_accum(v_tmp);
        count_r <= v_tmp;
        mode_r  <= ST_IDLE;
      elsif en_i = '1' and pass_q = '1' then
        count_r <= clamp_byte(sat_increment(count_r));
        mode_r  <= ST_RUN;
      else
        count_r <= sat_decrement(count_r);
        mode_r  <= ST_DONE;
      end if;
    end if;
  end process p_counter;

  --! @brief Output mapping generate block.
  gen_out : if G_WIDTH > 0 generate
    count_o <= std_logic_vector(count_r) when mode_r /= ST_IDLE and not is_zero_u(count_r) else (others => '0');
  end generate gen_out;

  --! @brief Auxiliary invariant generate block.
  gen_aux : if C_MIN_WIDTH <= C_MAX_WIDTH generate
    assert C_RESET_VAL = 0 report "invalid reset constant" severity note;
  end generate gen_aux;
end architecture rtl_main;

--! @brief Top-level configuration binding rtl_main to fixture_vhdl.
configuration fixture_vhdl_cfg of fixture_vhdl is
  for rtl_main
  end for;
end configuration fixture_vhdl_cfg;
