Control signals will be use the same name as the microcode ones. 
Every module will be one file in src/ and one in tb/ .
Only --std=08 and ieee.numeric_std.

Each vhdl module will describe the behaviour of the blocks, not the chips, so changes derive from this. What goes in and goes out behaves exactly the same.

Every register in the cpu will use rising_edge(clk), and not any other thing like on the digital simulation. Everything that works on the falling edge of the clock on the simulation will be changed to work on the rising edge given that in an FPGA, it doesnt exists those glitches that come from breadboards/simulation or 74xx chips working together. 

No tri-states inside. A bus with several drivers in digital becomes a mux selected by the drivers enable signal.

Names and active levels exactly like on the docs.

Reset asynchronous and active low (n_rst).

Some testbenches will be done by me (just to practice), the rest will be done by AI to check if my code was right. 


