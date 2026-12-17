# Program Counter

## Overview & Memory Layout

The Program Counter, or _PC_, is a 16-bit register that holds the address of the next instruction to be fetched. It is implemented as a 16-bit synchronous up counter with parallel load, using four 74161 4-bit binary counters.
### Initialization

At reset, the PC loads the hardwired vector `0xC000`, which is the start of ROM. This guarantees that after reset the CPU begins executing from a known location instead of `0x0000`.

<img src="../Attachments/pc_block.svg" alt="Program Counter Block Diagram" width="700" />

## Hardware Architecture & Data Path

The PC is built from four 74161 4-bit synchronous binary counters cascaded into a single 16-bit counter. The output of the PC is driven either onto the address bus, for normal fetching operations, or the data bus, for loading the PC into the RAM.

| Pin       | Bits | Direction | Active | Function                                                  |
| --------- | ---- | --------- | ------ | --------------------------------------------------------- |
| `A_IN`    | 16   | in        | -      | the address bus, what the PC loads                        |
| `A_OUT`   | 16   | tri-state | -      | to the address bus: the PC                                |
| `D_OUT`   | 8    | tri-state | -      | to the data bus: PCL or PCH                               |
| `PC_INC`  | 1    | in        | high   | count on the clock edge                                   |
| `nPC_LD`  | 1    | in        | low    | load `A_IN` on the clock edge                             |
| `PC_OE`   | 1    | in        | high   | 1 = the PC stops driving the address bus                  |
| `nPCL_OE` | 1    | in        | low    | put PCL on the data bus                                   |
| `nPCH_OE` | 1    | in        | low    | put PCH on the data bus                                   |
| `CLK`     | 1    | in        | -      | the CPU clock                                             |
| `RST`     | 1    | in        | high   | takes the PC off the address bus                          |
| `nRST`    | 1    | in        | low    | forces the load (of `0xC000`, from the Reset Buffer)      |

The four 74161s are chained with their carry: `PC_INC` goes to `ENP` of all four and to `ENT` of the first one, and each chip's `RCO` goes to `ENT` of the next one, so a chip only counts when all the ones below it are at `F`. Their `CLR` is tied high, so the PC has no clear: the reset goes through the load instead (see below).

The 74161 has no tri-state outputs, so the PC goes through 4 74245 buffers: 2 to the address bus (enabled by `PC_OE`), and one for each byte to the data bus (`nPCL_OE`, `nPCH_OE`), which is how `CALL` pushes the return address.
<img src="../Attachments/pc_dig.png" alt="Program Counter ICs" width="900" />

### Reset Circuit

During reset, the PC has to stop driving the address bus (the Reset Buffer drives `0xC000` on it) and load that address. Two gates force this, no matter what the control bits say:

| PC input       | Logic                | During reset                        |
| -------------- | -------------------- | ----------------------------------- |
| `/LD` (74161)  | `nPC_LD` AND `nRST`  | always 0, so it loads on every edge |
| `/OE` (74245s) | `PC_OE` OR `RST`     | always 1, so it's off the bus       |

At first these were XOR gates, which only worked if the microcode wasn't using `nPC_LD` or `PC_OE` at that moment. More about the whole reset in `reset.md`.

## Control Signals & Operations

| Signal    | Active Level | Function                                           |
| --------- | ------------ | -------------------------------------------------- |
| `PC_INC`  | HIGH         | Enables incrementing on the 74161s                 |
| `nPC_LD`  | LOW          | Enables parallel load into the PC from address bus |
| `PC_OE`   | *HIGH        | 1 = the PC stops driving the address bus           |
| `nPCL_OE` | LOW          | Outputs the PCL onto the data bus                  |
| `nPCH_OE` | LOW          | Outputs the PCH onto the data bus                  |
| `RST`     | HIGH         | Forces PC load from vector and disables output     |

_*note: `PC_OE` goes to the active-low OE of the 74245s, so while it's 0 (the default) the PC drives the address bus, and a 1 disconnects it. It's done that way so that the microprogrammer doesn't need to activate it on every "normal" instruction, only on the ones that put another address on the bus._

### Operations

| Operation                                                    | Signals triggered                  |
| ------------------------------------------------------------ | ---------------------------------- |
| Fetch (step 0)                                               | none: the PC drives the address bus by default |
| Step 1 of almost every instruction (see `design-decisions/fetch-execute-overlap.md`) | `PC_INC`             |
| Memory access with another address (MAR, XY, SP, zero page) | `PC_OE`                            |
| Jumps (`JMP MAR`, `JMP XY`, `JCC XY`, the last step of the direct jumps and of `RET`) | `PC_OE`, `nPC_LD` |
| `CALL` (pushing the return address)                          | `nPCH_OE`, then `nPCL_OE`          |
| Reset                                                        | `RST` (loads `0xC000`, see `reset.md`) |

## Timing, Latches & Critical Paths

The 74161 is a synchronous, edge-triggered counter. Its outputs change only on the rising edge of the clock, after the internal propagation delay `t_pd`.

Unlike the 74191 (in the SP, the MAR and XY), the 74161's load is synchronous too: `/LD` only decides what happens on the next edge, so it doesn't need to be ORed with the clock. In a jump, the address bus has to hold the target when the clock rises, and the PC loads it on that edge. The same step activates `PC_OE`, so the PC isn't driving the bus it's loading from.

The increment in step 1 works the same way: during the step the PC still holds the address of the word that was just fetched, and it only moves to the next one on the edge at the end of the step. That's why step 1 can also use the address bus for something else (with `PC_OE`), like in `LD REG, XY`.

## Verification

- `digital/tests/PC_tests.txt`: the reset loads `0xC000` from the address bus (even with `PC_INC` on) and keeps the PC off the bus, loading and counting, counting 600 times with the carry going through all four 74161s, and the outputs (the address bus, PCL and PCH on the data bus, and `PC_OE` turning the address bus output off).
- `digital/tests/check_cpu.py`: every program runs in `CPU.dig` and in the emulator at the same time, and the address bus and the IR are compared in every cycle, so every fetch, increment and jump of the PC is checked.

More about the tests in `verification.md`.

## Design Justifications

### 74161 Instead of 74191

The PC only needs to increment and load. It never needs to decrement. The 74161 is a dedicated up counter with parallel load, so it requires fewer control signals than the 74191. This makes the wiring simpler and the control logic smaller. The 74191 is still used for the Stack Pointer, MAR and XY register pair, because those need both increment and decrement.

## Physical TTL Mapping

| Part                                 | Chip                     | Quantity |
| ------------------------------------ | ------------------------ | -------- |
| Counter (16 bits)                    | 74161                    | 4        |
| Buffers (2 to the address bus, PCL and PCH to the data bus) | 74245 | 4  |
| Reset gates (`nPC_LD` AND `nRST`, `PC_OE` OR `RST`) | 1 AND (7408), 1 OR (7432) | shared |

That's 8 chips, plus the two gates, which are shared with other modules on the breadboard (see `reset.md`).
