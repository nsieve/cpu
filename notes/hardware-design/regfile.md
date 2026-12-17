# Register File

## Overview

The register file holds the 7 general purpose registers of the SFD-8, all of them 8 bits: B, C, D, E and F are regular registers, and X and Y also work together as a 16-bit up/down counter that can drive the address bus, so they can be used as a pointer (the XY pair).

Instructions pick the registers with two 3-bit fields: `[10:8]` is the destination register (Rdst) and `[7:5]` the source register (Rsrc), see `opcodes&microinstructions/instructiondecoding.md`. Each field goes to a 74138 decoder, so it gives 8 possible registers:

| A | B | C | D | E | F | X | Y |
| - | - | - | - | - | - | - | - |
| 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |

Register 0 is the accumulator, but A lives in the ALU module (see `alu.md`). For register 0 the register file only pulls `A_LD` or `A_OE` low, and the ALU does the rest.

<img src="../Attachments/regfile_block.svg" alt="Register File Block Diagram" width="700" />

The data moves like this:

- Every register loads from the data bus, and outputs to the data bus.
- The load decoder loads the register in `[10:8]`, and the output decoder puts the register in `[7:5]` on the data bus, so a `MOV B, C` takes one step: C goes on the bus and B loads it.
- X and Y can also put themselves on the address bus at the same time, as a 16-bit address with X as the high byte and Y as the low byte. That's how `LD REG, XY`, `ST XY, REG`, `JMP XY` and the rest of the XY instructions work.
- XY can count up or down by itself, without the ALU.

## Hardware Architecture

| Pin         | Bits | Direction | Active | Function                                                              |
| ----------- | ---- | --------- | ------ | --------------------------------------------------------------------- |
| `DB_IN`     | 8    | in        | -      | the data bus, the input of every register                             |
| `DB_OUT`    | 8    | tri-state | -      | to the data bus: the register picked by the output decoder           |
| `AB_OUT`    | 16   | tri-state | -      | to the address bus: XY (X is the high byte)                           |
| `B_10_8`    | 3    | in        | -      | `[10:8]` of the instruction: Rdst                                     |
| `B_7_5`     | 3    | in        | -      | `[7:5]` of the instruction: Rsrc                                      |
| `REG_LD_EN` | 1    | in        | high   | load the register in `[10:8]` (`REG_LD` in the microcode)             |
| `REG_OE_EN` | 1    | in        | high   | put the register in `[7:5]` on the data bus (`REG_OE` in the microcode) |
| `SRC_SEL`   | 1    | in        | high   | the output decoder reads `[10:8]` instead of `[7:5]`                  |
| `nXY_INC`   | 1    | in        | low    | XY counts on the clock edge                                           |
| `XY_DIR`    | 1    | in        | high   | the direction: 0 = up, 1 = down                                       |
| `nXYA_OE`   | 1    | in        | low    | put XY on the address bus                                             |
| `CLK`       | 1    | in        | -      | the CPU clock                                                         |
| `RST`       | 1    | in        | high   | clears B-F                                                            |
| `A_LD`      | 1    | out       | low    | load A (output 0 of the load decoder, to the ALU)                     |
| `A_OE`      | 1    | out       | low    | put A on the data bus (output 0 of the output decoder, to the ALU)    |

### Picking the Register

The two decoders are 74138s. Their outputs are active-low, which is what the 74173s and the 74245s want for their enables, so they go straight to the registers. Output 0 of each decoder goes out of the module as `A_LD` and `A_OE`.

Each decoder is enabled by its own control bit: `REG_LD_EN` (the load decoder) and `REG_OE_EN` (the output decoder) go to `G`, the active-high enable of the 74138. When they're off, the decoders still see the bits of the instruction, but all their outputs stay high, so nothing loads and nothing drives the bus. That's what lets an instruction use `[10:8]` as a subOp without loading a register (see `instructiondecoding.md`).

The other two enables (`/GA` and `/GB`) get the same control bit through an inverter of a 7404. That does the same as tying them to ground, because `G` already has the control bit, so the 7404 could go on the breadboard (it's also noted in `timing.md`).

In front of the output decoder there's the source mux, a 74157 (3 of its 4 sections). With `SRC_SEL = 0` the decoder reads `[7:5]`, and with `SRC_SEL = 1` it reads `[10:8]`. Only `ST Imm, REG` (the zero-page store) uses it, because the whole low byte is the address there, so its register has to be in `[10:8]`. The whole story is in `design-decisions/st-zeropage.md`.

### B, C, D, E and F

The Register file contains 74173 registers which paired up form an 8-bit register (each 74173 is 4 bits) with a load enable and output enable in them:

- The data enables (`DE1`, `DE2` in Digital) are tied together to the register's load line from the load decoder, and they load on the rising edge of the clock.
- The output enables (`OE1`, `OE2`) are tied together to the register's output line from the output decoder. The 74173 has tri-state outputs, so B-F go straight to the data bus without a buffer.
- `RST` goes to their clear pins, so B-F are 0 after a reset.

### X and Y

X and Y are 74191s, 4-bit synchronous up/down counters, also paired to make each 8-bit register. These do not contain buffers for the output, so each register has 2 74245 buffers: one for the output to the data bus (`X_OE` or `Y_OE`, from the output decoder), and one for the address bus (`nXYA_OE`, both at the same time). So there are 4 74245 in total.

The four 74191s are chained into one 16-bit counter: Y's low nibble, Y's high nibble, X's low nibble and X's high nibble. They all share the clock and `XY_DIR`. `nXY_INC` goes to the count enable (`/CE`) of the first one, and each chip's ripple clock output (`/RC`) goes to the `/CE` of the next one, so a chip only counts when all the ones below it are at their end (`F` going up, `0` going down). That's how `INC XY` goes from `0x12FF` to `0x1300`.

The 74191's load (`/PL`) is asynchronous, so the load lines of X and Y from the decoder are ORed with the clock (2 gates of a 7432) before going to `/PL`, the same as in the MAR and the SP (see Timing).

X and Y have no reset pin, so they power up with random values, and the reset doesn't clear them.

<img src="../Attachments/rfile_dig.png" alt="Register File in Digital" width="800" />

## Control Signals

| Signal      | Active Level | Function                                                     |
| ----------- | ------------ | ------------------------------------------------------------ |
| `REG_LD`    | HIGH         | Loads the register in `[10:8]` from the data bus             |
| `REG_OE`    | HIGH         | Drives the register in `[7:5]` (or `[10:8]`) onto the data bus |
| `SRC_SEL`   | HIGH         | The output decoder reads `[10:8]` instead of `[7:5]`         |
| `nXY_INC`   | LOW          | Enables counting on the XY pair                              |
| `XY_DIR`    | HIGH         | Sets the direction (LOW for `INC`, HIGH for `DEC`)           |
| `nXYA_OE`   | LOW          | Drives XY onto the address bus                               |
| `RST`       | HIGH         | Clears B-F                                                   |

### Operations

| Operation                                                          | Signals triggered                    |
| ------------------------------------------------------------------ | ------------------------------------ |
| `MOV REG, Imm`                                                     | `REG_LD` (+ `nIRD_OE`)               |
| `MOV REG, REG`                                                     | `REG_LD`, `REG_OE`                   |
| `LD REG, Imm` (zero page), `LD REG, MAR`, `LD REG, MAR+`, `POP REG` | `REG_LD` (+ `MEM_RD`)               |
| `ST MAR, REG`, `ST MAR+, REG`, `PUSH REG`                          | `REG_OE` (+ `MEM_WR`)                |
| `ST Imm, REG` (zero page)                                          | `REG_OE`, `SRC_SEL` (+ `MEM_WR`)     |
| `MOV MARL, REG`, `MOV MARH, REG`, ALU operations with a register   | `REG_OE`                             |
| `LD REG, XY`                                                       | `nXYA_OE`, `REG_LD` (+ `MEM_RD`)     |
| `LD REG, XY+`                                                      | `nXYA_OE`, `REG_LD`, `nXY_INC` (+ `MEM_RD`) |
| `ST XY, REG`                                                       | `nXYA_OE`, `REG_OE` (+ `MEM_WR`)     |
| `ST XY+, REG`                                                      | `nXYA_OE`, `REG_OE`, `nXY_INC` (+ `MEM_WR`) |
| `INC XY`                                                           | `nXY_INC`                            |
| `DEC XY`                                                           | `nXY_INC`, `XY_DIR`                  |
| ALU operations with `[XY]`                                         | `nXYA_OE` (+ `MEM_RD`)               |
| `JMP XY`, `JCC XY` (if taken), `CALL XY` (last step)               | `nXYA_OE` (+ `nPC_LD`)               |
| `MOV SP, XY`                                                       | `nXYA_OE` (+ `nSP_LD`)               |
| `MOV X, SPH`, `MOV Y, SPL`                                         | `REG_LD` (their subOps, 6 and 7, are the numbers of X and Y) |
| `LDT A, XY`, `LDT A, XY+`                                          | `nXYA_OE` in step 1, then `REG_LD` (or `nA_LD`) in step 2, and `nXY_INC` for `XY+` |
| `INC A`, `DEC A`, `SHR A`, `ROR A`                                 | `REG_LD` with `[10:8] = 0`, which pulls `A_LD` |

The bits in parentheses belong to other modules. Every one of these is step 1, except `POP REG` (step 2), the last step of `CALL XY` and step 2 of `LDT`.

A few things that aren't obvious from the table:

- With the auto-increment (`XY+`), the memory access uses the address from before, and XY counts on the clock edge at the end of the step, so the increment doesn't cost a cycle.
- `LD X, XY` and `LD Y, XY` don't exist, because X or Y would be the address and the destination at the same time (see Timing). `LD X, XY+` and `LD Y, XY+` don't exist either, because X and Y can't load while XY counts. The assembler rejects all four.
- `POP XY` is only a pseudo-instruction (`POP Y`, `POP X`), because the load decoder can only load one register per instruction.

## Timing

B-F load on the rising edge of the clock, like A. The decoders and the source mux only depend on the IR and the control bits, so they settle during the step, and the 74173 only looks at its data enables on the edge.

X and Y are different in two ways.

When counting, they're synchronous: they count on the rising edge of the clock, after the 74191's propagation delay. With the carry going through all 4 chips, the 16-bit count needs about 72 ns (95 ns worst case) before the edge, which fits easily (more in `timing.md`).

The load is asynchronous: while `/PL` is low, the 74191 follows its inputs. The OR with the clock makes `/PL` only go low while the clock is low, in the second half of the step, when the control bits are already stable. During that half the register follows the data bus, and it keeps whatever was there when the clock goes back high. More about this in `design-decisions/74191-loadsync.md`.

That transparent load is why `LD X, XY` and `LD Y, XY` can't work. X or Y is the address being read and the register being loaded at the same time, so the byte that arrives changes the address, the RAM answers with another byte, that one loads too, and so on until the clock rises. Digital does the same thing, and it's explained with an example in `timing.md`.

The longest path through the register file is an ALU operation with a register (`ADD A, B`): the output decoder and the 74173's output enable are on the way to the ALU and the flags. It gets the whole cycle, and it fits (see `timing.md`).

## Verification

- `digital/tests/RFILE_tests.txt`: storing a value in every register and reading it back through `[7:5]`, `A_LD` and `A_OE` for register 0 only, `SRC_SEL` reading `[10:8]`, XY on the address bus, XY counting up and down as one 16-bit register (across `0x12FF` / `0x1300` and `0xFFFF` / `0x0000`, and 600 steps each way), and `RST` clearing B-F but not X and Y.
- `digital/tests/check_cpu.py`: every program runs in `CPU.dig` and in the emulator at the same time, and A, X and Y are compared in every cycle. B-F aren't compared directly, but every time one of them is used it goes through the data or the address bus, which are.

More about the tests in `verification.md`.

## Design Justifications

### XY Registers as a Pointer Pair

The X and Y registers work as normal registers, since they can be accessed the same as any other register, but the key difference is that they can output at the same time to the 16-bit address bus.

The decision to have both X and Y registers be up/down counters is that, given that incrementing any register that's not the accumulator takes 3 instructions, and since these two registers work as a pointer, it's very common to need a quick increment or decrement. Having it ingrained was practically free (in terms of hardware), so I decided to make them work that way.

With the MAR, the CPU has two pointers at once: for example, XY can point to the source of a block copy while the MAR points to the destination (see `mar.md`).

## Physical TTL Mapping

| Part                                    | Chip                       | Quantity |
| --------------------------------------- | -------------------------- | -------- |
| B, C, D, E, F                           | 74173                      | 10       |
| X and Y (16-bit counter)                | 74191                      | 4        |
| Buffers (X and Y to the data bus and to the address bus) | 74245     | 4        |
| Load and output decoders                | 74138                      | 2        |
| Source mux                              | 74157 (3 of its 4 sections) | 1       |
| Load gating (X and Y loads OR CLK)      | 7432 (2 of its 4 gates)    | 1        |
| Decoder enables                         | 7404 (2 of its 6 inverters) | 1       |

That's 21 chips, plus the 7404, which could go (see Picking the Register). The free gates of the 7432 and the 7404 could be shared with other modules on the breadboard.
