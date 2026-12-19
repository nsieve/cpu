-- module to simulate two 74382 chips put together, and used in the alu

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu382 is
  port(
    a, b : in std_logic_vector(7 downto 0);
    s : in std_logic_vector(2 downto 0); -- mode selector
    cin : in std_logic; 
    f : out std_logic_vector(7 downto 0);
    cout, ovr : out std_logic -- C flag, V flag
  );
end entity;

architecture rtl of alu382 is
  signal x, y : unsigned(7 downto 0);
  signal sum : unsigned(8 downto 0);
begin 
-- no subtraction, it adds the complement -> A - B = A + not B + Cin
  with s select
    x <= not unsigned(a) when "001",
         unsigned(a) when others;

  with s select
    y <= not unsigned(b) when "010",
         unsigned(b) when others;

  sum <= ('0' & x) + ('0' & y) + cin; -- for arithmetic operations

  with s select
    f <= a xor b when "100",
         a or b  when "101",
         a and b when "110",
         x"00"   when "000",
         x"FF"   when "111",
         std_logic_vector(sum(7 downto 0)) when others;

  cout <= sum(8) when s = "001" or s = "010" or s = "011" else '0';

  ovr <= (x(7) xnor y(7)) and (x(7) xor sum(7)) when s = "001" or s = "010" or s = "011" else '0';

end architecture;
  
