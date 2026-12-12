# 74191 Load Synchronization

The 74191 ICs are 4-bit synchronous, reversible, up/down binary counters. Although they operate synchronously, the load control works asynchronously.

They are used in three places on the CPU: the XY register pair in the Register File, the Stack Pointer, and the MAR. In all of them they are wired almost identically, and it's solved the same way.

For the XY register pair, the 74138 decoder outputs are active-low. For the SP and the MAR, the load signals come from the microprogrammed Control Unit, and they can be coded to be output high by default, and only when loading they go low.

The way this is solved so that loads can be done safely is to only load while the clock is low, in the second half of the step, since the instructions and (most of) the CPU work on the rising edge of the clock.

The 74191's load input is active-low, so if I wanted to only load when the load bit is low and also on the falling edge of the clock:

| Load bit | CLK | Output |
| -------- | --- | ------ |
| 0        | 0   | 0      |
| 0        | 1   | 1      |
| 1        | 0   | 1      |
| 1        | 1   | 1      |

So just an OR gate would solve this.

This doesn't make the load edge-triggered: while the output of the OR is low (the whole second half of the step), the 74191 follows its inputs, and when the clock goes back high it keeps whatever was there at that moment. That's fine, because the data is already stable by then. The module tests show it too (`digital/tests/MAR_tests.txt`): if the data changes while the load is on, the register follows it.