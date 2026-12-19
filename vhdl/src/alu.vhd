-- alu module (alu.md doc)

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu is
  port(
  d_in : in std_logic_vector(7 downto 0);
  d_out : out std_logic_vector(7 downto 0);
  a_ld, na_ld, a_sel : in std_logic; -- no a_oe -> its moved to the cpu module (no use here cuz no tristates)
  alu_s : in std_logic_vector(2 downto 0); -- ALU_S0-S2
  alu_cin, nshr_oe, shr_in0 : in std_logic; 
  clk, n_rst : in std_logic;
  flag_z, flag_c, flag_n, flag_v : out std_logic
  );
end entity;

architecture rtl of alu is 
  signal input_mux : std_logic_vector(7 downto 0);
  signal acc : std_logic_vector(7 downto 0);
  signal alu_f : std_logic_vector(7 downto 0);
  signal alu_cout, alu_ovr : std_logic; -- c and v flags that go to flag mux
begin
  alu_382 : entity work.alu382 port map(
    a => acc,
    b => d_in,
    s => alu_s,
    cin => alu_cin,
    f => alu_f,
    cout => alu_cout,
    ovr => alu_ovr
  );

  -- input mux
  input_mux <= d_in when a_sel = '0' else alu_f;

  -- accumulator
  process(clk, n_rst)
  begin
    if n_rst = '0' then
      acc <= (others => '0');
    elsif rising_edge(clk) then
      if a_ld = '0' or na_ld = '0' then
        acc <= input_mux;
      end if;
    end if;
  end process;
 
  -- d_out selecting between the shift buffer and accumulator buffer
  d_out <= shr_in0 & acc(7 downto 1) when nshr_oe = '0' else acc;

  -- z flag
  flag_z <= nor alu_f;
  
  -- n flag
  flag_n <= alu_f(7);

  -- c flag
  flag_c <= acc(0) when nshr_oe = '0' else alu_cout;

  --v flag
  flag_v <= '0' when nshr_oe = '0' else alu_ovr;

end architecture;

