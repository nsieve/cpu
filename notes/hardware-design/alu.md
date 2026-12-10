# Arithmetic Logic Unit

## Overview

The SFD-8 is an accumulator machine: every arithmetic and logic operation takes A as one of its operands and puts the result back into A. The ALU module holds everything around that: the accumulator itself, the mux in front of it, the ALU (two 74382), the shift right buffer and the logic that makes the flags.

<img src="../Attachments/alu_block.svg" alt="ALU Block Diagram" width="700" />

The data moves like this:

- A always goes to input A of the ALU.
- Input B of the ALU is the data bus, so B is whatever the microcode puts there: a register, the immediate from the IR, or a byte from memory.
- The result never goes to the data bus. It goes back into A, through the mux (`A_SEL = 1`). There used to be a buffer that put it on the bus, but nothing used it, so it was removed (see `design-decisions/alu-subops.md`).
- A can go to the data bus in two ways: as it is (`A_OE`), or shifted one bit to the right (`nSHR_OE`), which is how `SHR` and `ROR` work.
- The flags (Z, C, N, V) are always being output to the Status Register, which decides which ones load (see `statreg.md`).

## Hardware Architecture

| Pin               | Bits   | Direction | Active | Function                                                               |
| ----------------- | ------ | --------- | ------ | ---------------------------------------------------------------------- |
| `D_IN`            | 8      | in        | -      | the data bus: input B of the ALU, and input 0 of the mux                |
| `D_OUT`           | 8      | tri-state | -      | to the data bus: A, or A shifted right                                 |
| `A_LD`            | 1      | in        | low    | load A (from the register file's load decoder)                         |
| `nA_LD`           | 1      | in        | low    | load A (from the control unit, for the ALU operations)                 |
| `A_OE`            | 1      | in        | low    | put A on the data bus (from the register file's output decoder)        |
| `A_SEL`           | 1      | in        | high   | the input of A: 0 = data bus, 1 = ALU result                           |
| `ALU_S0`-`ALU_S2` | 3      | in        | high   | the function of the 74382s                                             |
| `ALU_CIN`         | 1      | in        | high   | carry in                                                               |
| `nSHR_OE`         | 1      | in        | low    | put A shifted right on the data bus, and switch C and V to the shift   |
| `SHR_IN0`         | 1      | in        | high   | bit 7 of the shifted value                                             |
| `CLK`             | 1      | in        | -      | the CPU clock                                                          |
| `RST`             | 1      | in        | high   | clears A                                                               |
| `Z/C/N/V FLAG`    | 1 each | out       | high   | the flags, to the Status Register                                      |

`A_LD` and `A_OE` are active low even though their names don't start with n, because they come out of the register file's 74138 decoders (A is register 0).

### Accumulator

A is two 74173 (4 bits each), and it loads on the rising edge of the clock. It has two load signals, joined with an AND gate (7408), so it loads when either of them is low:

- `A_LD` comes from the register file's load decoder, like the load of any other register. It's used when A is just a register: `MOV A, B`, `LD A, XY`, `POP A`, ...
- `nA_LD` comes straight from the control unit, and the ALU operations use it. They need `[10:8]` of the instruction for the operation (ADD, SUB, AND, ...), so they can't use the decoder, which would read `[10:8]` as the register to load.

`RST` goes to the reset pins of the 74173s, so A is 0 after a reset.

In front of A there's a mux, two 74257: with `A_SEL = 0`, A loads from the data bus, and with `A_SEL = 1`, from the ALU.

### ALU

The ALU is two 74382, the low one for bits 0-3 and the high one for bits 4-7, with the carry out of the low one going into the carry in of the high one. They always work on A and the data bus, and `S2-S0` picks the function:

| S   | Function   | Result            |
| --- | ---------- | ----------------- |
| 000 | clear      | `0x00`            |
| 001 | B minus A  | B + NOT(A) + Cin  |
| 010 | A minus B  | A + NOT(B) + Cin  |
| 011 | A plus B   | A + B + Cin       |
| 100 | XOR        | A XOR B           |
| 101 | OR         | A OR B            |
| 110 | AND        | A AND B           |
| 111 | preset     | `0xFF`            |

The 74382 never really subtracts: it adds the complement. So `A - B` is `A + NOT(B) + 1`, which is why `SUB` sets the carry in to 1. The microcode only uses functions 010, 011, 100, 101 and 110.

### Shift Right Buffer

There's no shifter chip, it's only wiring into a 74245: bits 7 to 1 of A go into bits 6 to 0 of the buffer, and `SHR_IN0` goes into bit 7. With `nSHR_OE` low, A shifted right is on the data bus, and the same step loads it back into A (with `A_LD`, from the data bus).

### Flags

| Flag | Comes from                                                                  |
| ---- | --------------------------------------------------------------------------- |
| Z    | 1 when the result is 0: four NOR gates (7402) for the 8 bits, and a 4-input AND (7421) for their outputs |
| N    | bit 7 of the result                                                         |
| C    | the carry out of the high 74382, or A[0] during a shift                     |
| V    | the overflow of the high 74382, or 0 during a shift                         |

C and V go through a 74157, with `nSHR_OE` as its select. Normally it passes the carry and overflow of the 74382, but while the shift right buffer is on, it passes A[0] (the bit that falls out) and 0. That's how `SHR` and `ROR` put the bit they shift out into C.

<img src="../Attachments/alu_dig.png" alt="ALU in Digital" width="800" />

## Control Signals

### In the Instructions

| Instruction        | S   | Cin  | B                        | Result goes to          | Flags loaded |
| ------------------ | --- | ---- | ------------------------ | ----------------------- | ------------ |
| `ADD`              | 011 | 0    | the data bus             | A (`nA_LD`, `A_SEL = 1`) | Z, N, C, V   |
| `ADC`              | 011 | C    | the data bus             | A                       | Z, N, C, V   |
| `SUB`              | 010 | 1    | the data bus             | A                       | Z, N, C, V   |
| `SBC`              | 010 | C    | the data bus             | A                       | Z, N, C, V   |
| `CP`               | 010 | 1    | the data bus             | nowhere                 | Z, N, C, V   |
| `AND`              | 110 | 0    | the data bus             | A                       | Z, N         |
| `OR`               | 101 | 0    | the data bus             | A                       | Z, N         |
| `XOR`              | 100 | 0    | the data bus             | A                       | Z, N         |
| `INC A`            | 011 | 1    | the IR's low byte (`0x00`) | A                     | Z, N, C, V   |
| `DEC A`            | 010 | 0    | the IR's low byte (`0x00`) | A                     | Z, N, C, V   |
| `SHR A`            | -   | -    | -                        | data bus (`nSHR_OE`), then A (`A_LD`) | C, V |
| `ROR A`            | -   | -    | -                        | data bus (`nSHR_OE`), then A (`A_LD`) | C, V |
| `MOV A, reg`, `LD A, ...` | - | - | -                       | (A loads the data bus with `A_LD`) | none |

The ALU operations can take B from a register, an immediate or memory (`ADD A, B`, `ADD A, 0x05`, `ADD A, [0x20]`, `ADD A, [XY]`). For the ALU it's the same, only what the microcode puts on the data bus changes.

A few things that aren't obvious from the table:

- `ADC` and `SBC` don't have a wire from the C flag to the carry in. C is part of the control unit's address, so the microcode sets `ALU_CIN` only when C = 1. `ROR` does the same with `SHR_IN0`, so the old C goes into bit 7.
- `INC A` and `DEC A` add the IR's low byte, which the assembler always leaves at `0x00` (it's a limitation in `planning/issues.md`).
- After a subtraction or a `CP`, C = 1 means there was no borrow (A >= B, unsigned), because of the A + NOT(B) + 1. That's what `JC` and `JNC` see after a `CP`.
- The logic operations only load Z and N, so C and V keep their value. The shifts only load C and V (Z and N aren't right during a shift, they come from the ALU, not from the shifted value).

## Timing

The 74173s load on the rising edge of the clock. The ALU and the flag logic are combinational, so during an ALU operation the result and the flags settle during the step, and on the edge at the end of it A loads the result and the Status Register loads the flags at the same time. A only changes after that edge, so the ALU's input can't change under its own result.

## Verification

- `digital/tests/ALU_tests.txt`: loading A with `A_LD` and with `nA_LD`, every function of the 74382 with its flags (with and without carry in, and C = 1 meaning no borrow), the result going back into A, and the shift with C = A[0] and V = 0.
- `digital/tests/check_cpu.py`: every program runs in `CPU.dig` and in the emulator at the same time, and A and the flags are compared in every cycle.

## Physical TTL Mapping

| Part                     | Chip                                     | Quantity |
| ------------------------ | ---------------------------------------- | -------- |
| ALU                      | 74382                                    | 2        |
| Accumulator              | 74173                                    | 2        |
| Accumulator input mux    | 74257                                    | 2        |
| Buffers (A and the shift) | 74245                                   | 2        |
| C and V mux              | 74157                                    | 1        |
| Zero detect              | 7402 (4 gates) + 7421 (1 of its 2 gates) | 1 each   |
| Load (`A_LD` AND `nA_LD`) | 7408 (1 of its 4 gates)                 | 1        |

That's 12 chips. The free gates of the 7408 and the 7421 could be shared with other modules on the breadboard.
