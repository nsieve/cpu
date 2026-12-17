# Reset

## Overview

When the CPU starts, almost everything inside it holds random values: the PC, the IR, the micro-PC, the flags and the registers. The reset puts the CPU in a known state, so it always starts the same way:

- the PC loads `0xC000`, the start of the ROM (see `memory_map.md`)
- the micro-PC goes to step 0, so the first thing the CPU does is a fetch
- nothing else does anything while the reset is active (no loads, no writes, nothing driving the buses)

The registers A-F are cleared to 0 (`RST` goes to the reset pins of their 74173s). X, Y, the flags, the SP and the MAR are not reset, so the program has to initialize whatever it uses.

The reset is a button. To reset the CPU, I press it and release it while the clock is running (or while I pulse the manual clock). It doesn't matter when I press it, or for how long, and there's no manual sequence to follow.

<img src="../Attachments/reset_block.svg" alt="Reset Block Diagram" width="700" />

## Hardware Architecture

The reset touches 6 parts of the CPU:

| Part                          | What it does during reset                                         |
| ----------------------------- | ----------------------------------------------------------------- |
| Reset synchronizer (`RST_HARDWARE.dig`) | turns the button into `RST` / `nRST`, synced with the clock |
| Reset Buffer                  | drives `0xC000` onto the address bus (see `address_buffers.md`)   |
| Program Counter               | stops driving the address bus and loads `0xC000`                  |
| Control Unit                  | the EPROMs turn off, and the micro-PC is cleared                  |
| ALU                           | clears A                                                          |
| Register File                 | clears B-F (X and Y aren't cleared)                               |

### Reset Synchronizer

<img src="../Attachments/rst_dig.png" alt="Reset synchronizer" width="500" />

The button goes through a 7474 (2 D flip-flops) before reaching the rest of the CPU, so `RST` and `nRST` only change right after a clock edge, never in the middle of a step:

| Pin   | Connected to                  |
| ----- | ----------------------------- |
| /PRE1 | the button (`RST_IN`, active-low) |
| D1    | GND                           |
| Q1    | D2                            |
| Q2    | `RST`                         |
| /Q2   | `nRST`, and back into /CLR1   |

1. When I press the button, the preset of the first flip-flop sets Q1 to 1 right away, even between clock edges, so no press gets lost, even a very short one.
2. On the next clock edge, the second flip-flop copies it: `RST` goes to 1 and `nRST` to 0. From here on, the CPU is in reset.
3. `nRST` also clears the first flip-flop through /CLR1. While the button is still pressed, the preset keeps Q1 at 1, so the reset continues.
4. Once I release the button, Q1 stays at 0 (D1 is tied to GND), and on the next edge `RST` goes back to 0.

So the reset always lasts at least one full clock cycle, and it starts and ends right after a clock edge. The edge where it ends is also the last edge the CPU sees in reset, so the PC loads `0xC000` and the micro-PC clears one last time, and the next cycle is a clean step 0.

The button is active-low because a real button is usually connected to GND with a pull-up resistor, so it's 0 when pressed. In the simulation it's a button with "Active Low" enabled, so it works the same.

### Program Counter

The PC drives the address bus by default (`PC_OE` = 0), and it would be driving it at the same time as the Reset Buffer. So the reset forces two things on the PC, no matter what the control bits say:

| PC input            | Logic                    | During reset                       |
| ------------------- | ------------------------ | ---------------------------------- |
| `/LD` (74161)       | `nPC_LD` AND `nRST`      | always 0, so it loads on every edge |
| `/OE` (74245s)      | `PC_OE` OR `RST`         | always 1, so it's off the bus      |

### Control Unit

Two things happen in the Control Unit:

- The micro-PC's clear is `nMPC_RST` AND `nRST`, so during reset the 74163 goes to 0 on every edge. The clear has priority over the enables, so this also gets the CPU out of `HALT`.
- `nRST` is connected to the output enable (`sel`) of the 3 EPROMs. During reset, they stop outputting, and every control line is pulled to its inactive value by a resistor: a pull-up for the active-low bits (`n...`) and a pull-down for the active-high ones. So during reset, every control bit is inactive.

The pull resistors are needed because otherwise the control lines would float and take random values. These are the inactive values of each EPROM (from `active_low_mask` in `crom_programmer.py`):

| EPROM | Inactive word | Pull-down bits          | Pull-up bits             |
| ----- | ------------- | ----------------------- | ------------------------ |
| 1     | `0x2FFA`      | 0, 2, 12, 14-15         | 1, 3-11, 13              |
| 2     | `0xA0F8`      | 0-2, 8-12, 14           | 3-7, 13, 15              |
| 3     | `0x1DEB`      | 2, 4, 9, 13-15 (unused) | 0-1, 3, 5-8, 10 (`nHALT`), 11-12 (`nJ_LD`, `nJ_OE`) |

## Timing

Everything in the reset happens on clock edges:

| Edge             | What happens                                                                 |
| ---------------- | ---------------------------------------------------------------------------- |
| first edge after the press | `RST` = 1. The EPROMs turn off, the PC gets off the bus, the Reset Buffer drives `0xC000` |
| every edge in reset | the PC loads `0xC000`, the micro-PC is cleared                            |
| first edge after the release | the PC and micro-PC load and clear one last time, then `RST` = 0    |
| next cycle       | step 0 (fetch) of the instruction at `0xC000`                               |

## Verification

- `digital/tests/RST_HARDWARE_tests.txt`: the power-on reset (the inputs start at 0, like with Digital's Reset), pressing the button (nothing until the next edge), holding it, releasing it (still in reset until the next edge), and a press shorter than a clock period still being caught.
- The other module tests check what the reset does in each module: the PC loading `0xC000` (`PC_tests.txt`), the Reset Buffer (`addr_buffer_tests.txt`), every control bit off (`CTRLUNIT_tests.txt`), and A and B-F cleared (`ALU_tests.txt`, `RFILE_tests.txt`).
- `digital/tests/check_cpu.py`: every program starts with the reset, and the first fetch has to be at `0xC000` in step 0, like in the emulator.

More about the tests in `verification.md`.

## Design Justifications

### Why AND/OR Instead of XOR

At first, the PC used 2 XOR gates: `nPC_LD` XOR `RST` and `PC_OE` XOR `RST`. It worked with the manual sequence, but an XOR inverts the control bit instead of forcing it. If the microcode had `nPC_LD` = 0 or `PC_OE` = 1 at the moment of the reset, the XOR would flip it the wrong way: the PC wouldn't load, or it would drive the address bus together with the Reset Buffer. With AND/OR, the reset wins no matter what the control bits are.

### Why Turn Off the EPROMs

The micro-PC's clear is synchronous, so in the first cycle of the reset, the micro-PC is still in whatever step the CPU was in when I pressed the button, and the EPROMs keep outputting that step. If that step had something else driving the address bus (the MAR, XY, the SP or the zero page), it would short with the Reset Buffer. In the simulation this gave a random error, depending on which instruction was running when I pressed reset.

Turning off the EPROMs during the reset means no control bit can be active, from the very first cycle. It also protects the RAM, since `MEM_WR` can't be active either. The cost is the pull resistors on the 45 control lines: 28 pull-ups (the active-low bits) and 17 pull-downs. The 3 unused outputs of EPROM 3 aren't connected to anything, so they don't need one.

Four of those lines wouldn't strictly need a pull, because the reset already overrides them: `nPC_LD` and `nMPC_RST` go through an AND with `nRST`, `PC_OE` through an OR with `RST`, and `nHALT` doesn't matter while the micro-PC is being cleared. They get one anyway, because a floating CMOS input can oscillate and draw current even when the gate's output doesn't depend on it.

### Why Synchronize the Button

Without the 7474, the reset could start or end in the middle of a step, and I had to follow a specific order with the button and the clock. With it, the order doesn't matter anymore.

## Power-on Reset

On the breadboard, the CPU resets itself when it's powered on, with a resistor, a capacitor and a Schmitt-trigger inverter (74HC14) in front of `RST_IN`:

```
VCC ──┤├── node ──┬── 74HC14 ── RST_IN (7474 /PRE1)
     C (1-10µF)   │
                 R (10k-100k)
                  │
                 GND

button: from node to VCC
```

At power-on the capacitor is empty, so the node starts at VCC and the CPU is in reset. As the capacitor charges, the node falls, and when it crosses the threshold of the Schmitt trigger, the reset ends cleanly (about 0.1 s with 10k and 10µF). The button goes from the node to VCC, so it also gets debounced: pressing it sets the node to VCC right away, and releasing it lets it fall slowly, so the bounces don't do anything.

So the CPU starts running the program as soon as it gets +5V, and the button still works the same way to reset it again later.

The simulation already does this: in `CPU.dig` the button is ANDed with Digital's Reset component, which keeps `RST_IN` low while the simulation starts, so the CPU resets itself every time the simulation starts. The RC and the 74HC14 do the same thing on the breadboard.

## Physical TTL Mapping

| Part                      | Chip                    | Quantity |
| ------------------------- | ----------------------- | -------- |
| Reset synchronizer        | 7474                    | 1        |
| PC reset gates            | 1 AND (7408), 1 OR (7432) | shared |
| Micro-PC clear            | 1 AND (7408)            | shared |
| Control line pulls        | resistor networks (45 lines) | 6-7 |
| Reset Buffer              | 74245 (see `address_buffers.md`) | 2 |
| Power-on reset            | 74HC14 (1 of its 6 inverters), a resistor and a capacitor | 1 |

The gates are shared with other modules on the breadboard, so they're not counted as full chips here. The pull-ups and the pull-downs can't share a bussed network (its common pin goes to VCC or to GND), so the 45 lines take 6 networks of 9 resistors (4 for the pull-ups, 2 for the pull-downs) or 7 of 8. Apart from the 74HC14 of the power-on reset, no inverters are needed: the 7474 outputs both `RST` and `nRST`, so every module takes the polarity it needs straight from it.
