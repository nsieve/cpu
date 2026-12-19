library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity alu_tb is
end entity;

architecture sim of alu_tb is
  signal d_in, d_out : std_logic_vector(7 downto 0);
  signal alu_s : std_logic_vector(2 downto 0);
  signal a_ld, na_ld, a_sel, alu_cin, nshr_oe, shr_in0, n_rst,
  flag_z, flag_c, flag_n, flag_v : std_logic;
  signal clk : std_logic := '0';
begin
  clk <= not clk after 5 ns;
  dut : entity work.alu
  port map(d_in => d_in, d_out => d_out, alu_s => alu_s, a_ld => a_ld,
    na_ld => na_ld, a_sel => a_sel, alu_cin => alu_cin, nshr_oe => nshr_oe,
    shr_in0 => shr_in0, clk => clk, n_rst => n_rst, flag_z => flag_z,
    flag_c => flag_c, flag_n => flag_n, flag_v => flag_v);

  stim : process

    -- every input back to inactive, so each step only sets what it uses
    -- (signals keep their last value, so without this a load from the
    -- previous step would still be active)
    procedure defaults is
    begin
      n_rst <= '1'; a_ld <= '1'; na_ld <= '1'; a_sel <= '0'; nshr_oe <= '1';
      alu_s <= "000"; alu_cin <= '0'; shr_in0 <= '0'; d_in <= x"00";
    end procedure;

    -- before the edge: the combinational outputs
    procedure check_flags(z, n, c, v : std_logic; name : string) is
    begin
      assert flag_z = z and flag_n = n and flag_c = c and flag_v = v
        report name & ": got Z=" & to_string(flag_z) & " N=" & to_string(flag_n)
             & " C=" & to_string(flag_c) & " V=" & to_string(flag_v)
        severity error;
    end procedure;

    procedure check_c_v(c, v : std_logic; name : string) is
    begin
      assert flag_c = c and flag_v = v
        report name & ": got C=" & to_string(flag_c) & " V=" & to_string(flag_v)
        severity error;
    end procedure;

    procedure check_out(expected : std_logic_vector(7 downto 0); name : string) is
    begin
      assert d_out = expected
        report name & ": got d_out=" & to_hstring(d_out)
             & ", expected " & to_hstring(expected)
        severity error;
    end procedure;

  begin
    -- each step: set inputs on the falling edge, check the flags 1 ns later,
    -- let the rising edge load A, check d_out 1 ns after it

    -- 0: reset clears A and wins over a load
    wait until falling_edge(clk);
    defaults; n_rst <= '0'; d_in <= x"FF"; a_ld <= '0';
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"00", "0 reset");

    -- 1: load from the bus with a_ld
    wait until falling_edge(clk);
    defaults; d_in <= x"42"; a_ld <= '0';
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"42", "1 load a_ld");

    -- 2: no load, A holds its value
    wait until falling_edge(clk);
    defaults; d_in <= x"99";
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"42", "2 hold");

    -- 3: load from the bus with na_ld
    wait until falling_edge(clk);
    defaults; d_in <= x"05"; na_ld <= '0';
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"05", "3 load na_ld");

    -- 4: ADD, result goes into A (05 + 03)
    wait until falling_edge(clk);
    defaults; d_in <= x"03"; alu_s <= "011"; a_sel <= '1'; na_ld <= '0';
    wait for 1 ns;
    check_flags('0', '0', '0', '0', "4 ADD");
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"08", "4 ADD");

    -- 5: accumulates (08 + 03)
    wait until falling_edge(clk);
    defaults; d_in <= x"03"; alu_s <= "011"; a_sel <= '1'; na_ld <= '0';
    wait for 1 ns;
    check_flags('0', '0', '0', '0', "5 ADD again");
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"0B", "5 ADD again");

    -- 6: set up the overflow case
    wait until falling_edge(clk);
    defaults; d_in <= x"7F"; a_ld <= '0';
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"7F", "6 load 7F");

    -- 7: N and V (7F + 01)
    wait until falling_edge(clk);
    defaults; d_in <= x"01"; alu_s <= "011"; a_sel <= '1'; na_ld <= '0';
    wait for 1 ns;
    check_flags('0', '1', '0', '1', "7 ADD overflow");
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"80", "7 ADD overflow");

    -- 8: Z and C (80 + 80)
    wait until falling_edge(clk);
    defaults; d_in <= x"80"; alu_s <= "011"; a_sel <= '1'; na_ld <= '0';
    wait for 1 ns;
    check_flags('1', '0', '1', '1', "8 ADD zero carry");
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"00", "8 ADD zero carry");

    -- 9: SUB with borrow (00 - 01)
    wait until falling_edge(clk);
    defaults; d_in <= x"01"; alu_s <= "010"; alu_cin <= '1'; a_sel <= '1'; na_ld <= '0';
    wait for 1 ns;
    check_flags('0', '1', '0', '0', "9 SUB borrow");
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"FF", "9 SUB borrow");

    -- 10: AND (FF and F0)
    wait until falling_edge(clk);
    defaults; d_in <= x"F0"; alu_s <= "110"; a_sel <= '1'; na_ld <= '0';
    wait for 1 ns;
    check_flags('0', '1', '0', '0', "10 AND");
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"F0", "10 AND");

    -- 11: set up a shift with A0 = 1
    wait until falling_edge(clk);
    defaults; d_in <= x"81"; a_ld <= '0';
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"81", "11 load 81");

    -- 12: SHR: C = A0, V forced to 0. The 382 is set to give the opposite
    -- (B minus A: 7E + 02 = 80, cout 0, ovr 1), so a backwards mux fails
    wait until falling_edge(clk);
    defaults; nshr_oe <= '0'; alu_s <= "001"; d_in <= x"02";
    wait for 1 ns;
    check_out(x"40", "12 SHR");
    check_c_v('1', '0', "12 SHR");
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"40", "12 SHR, A unchanged");

    -- 13: ROR: shr_in0 goes into bit 7
    wait until falling_edge(clk);
    defaults; nshr_oe <= '0'; shr_in0 <= '1';
    wait for 1 ns;
    check_out(x"C0", "13 ROR");
    check_c_v('1', '0', "13 ROR");
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"C0", "13 ROR, A unchanged");

    -- 14: the shifts didn't change A, and C/V are back to the 382
    -- (clear function: f = 00, so Z = 1)
    wait until falling_edge(clk);
    defaults;
    wait for 1 ns;
    check_flags('1', '0', '0', '0', "14 back to normal");
    wait until rising_edge(clk); wait for 1 ns;
    check_out(x"81", "14 back to normal");

    report "alu_tb done";
    std.env.stop;
  end process;
end architecture;
