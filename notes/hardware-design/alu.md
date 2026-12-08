# Arithmetic Logic Unit

Since this is an accumulator-based architecture, I want to start with the Arithmetic Logic Unit. This is the single most important component of the CPU, and designing it first establishes the core datapath that the microcode unit, the register file, etc. will build upon.

## Hardware Architectural Overview

The ALU module holds the accumulator (A), the multiplexer in front of it, the ALU itself (two 74382), the shifter and the logic that generates the flags.

- Input A: Hardwired directly to the output of the accumulator
- Input B: Connected to the data bus
- Output path: Connected to the second input of the mux in front of the accumulator (`A_SEL = 1`), so the result always goes back into A. It never goes to the data bus (there used to be a buffer for that, but it was never used, see `design-decisions/alu-subops.md`).
- Accumulator output: Although its constantly outputting to the input A of the ALU, it's connected to 2 buffers that go to the data bus: one for A itself (`A_OE`) and one for A shifted right (`nSHR_OE`), which `SHR` and `ROR` share.
- Flags: Z, C, N and V are always being output to the Status Register, which decides when to load them.

### Pinouts

| Pin                  | Bits | Direction | Active | Function                                                              |
| -------------------- | ---- | --------- | ------ | --------------------------------------------------------------------- |
| `D_IN`               | 8    | in        | -      | the data bus: input B of the ALU, and input 0 of the accumulator's mux |
| `D_OUT`              | 8    | tri-state | -      | to the data bus: A, or A shifted right                                |
| `A_LD`               | 1    | in        | low    | load A (from the register file's load decoder)                       |
| `nA_LD`              | 1    | in        | low    | load A (from the control unit, for the ALU operations)               |
| `A_OE`               | 1    | in        | low    | put A on the data bus (from the register file's output decoder)      |
| `A_SEL`              | 1    | in        | high   | accumulator input: 0 = data bus, 1 = ALU result                       |
| `ALU_S0`-`ALU_S2`    | 3    | in        | high   | the 74382's function                                                  |
| `ALU_CIN`            | 1    | in        | high   | carry in                                                              |
| `nSHR_OE`            | 1    | in        | low    | put A shifted right on the data bus, and switch C and V to the shifter |
| `SHR_IN0`            | 1    | in        | high   | bit 7 of the shifted value                                            |
| `CLK`                | 1    | in        | -      | clock                                                                 |
| `RST`                | 1    | in        | high   | clears A                                                              |
| `Z/C/N/V FLAG`       | 1 each | out     | high   | the flags, to the Status Register                                     |

`A_LD` and `A_OE` are active low even though their names don't start with n, because they come out of the 74138 decoders of the register file (A is register 0).

## Internal Architecture

<img src="../Attachments/alu_block.svg" alt="ALU Block Diagram" width="700" />

- Accumulator: two 74173. It loads on the rising clock edge when `A_LD` or `nA_LD` is low. The two are joined with an AND gate (7408), since they are active low. `A_LD` is used when A is just a register (`MOV A, B`, `LD A, XY`, ...), and `nA_LD` by the ALU operations, which use `[10:8]` for the operation instead of the register, so they can't go through the register file's decoder. `RST` clears it.
- Input mux: two 74257, which pick between the data bus (`A_SEL = 0`) and the ALU result (`A_SEL = 1`).
- Shifter: there's no chip, only wiring. The buffer takes bits 7 to 1 of A into bits 6 to 0, and `SHR_IN0` as bit 7.
- Zero detect: four NOR gates (7402) for the 8 bits of the result, and a 4-input AND gate (7421) for their 4 outputs.
- Flag mux: a 74157 for C and V, explained in the Status Flag Generation section.

The circuit in Digital:

<img src="../Attachments/alu_dig.png" alt="ALU in Digital" width="800" />

## Control Pins & Operation Table

### 74382 Core Logic (ALU)

| Instruction | S2  | S1  | S0  | Cin      | Selected Operation |
| ----------- | --- | --- | --- | -------- | ------------------ |
| ADD         | 0   | 1   | 1   | 0        | $A+B$              |
| ADC         | 0   | 1   | 1   | `C_FLAG` | $A+B+C$            |
| SUB/CP      | 0   | 1   | 0   | 1        | $A-B$              |
| SBC         | 0   | 1   | 0   | `C_FLAG` | $A-B-1+C$          |
| INC A       | 0   | 1   | 1   | 1        | $A+0+1$            |
| DEC A       | 0   | 1   | 0   | 0        | $A-0-1$            |
| AND         | 1   | 1   | 0   | X        | $A \& B$           |
| OR          | 1   | 0   | 1   | X        | $A \| B$           |
| XOR         | 1   | 0   | 0   | X        | $A\oplus B$        |

Every operation works with a register, an immediate, or memory (`ADD A, B`, `ADD A, 0x05`, `ADD A, [0x20]`, `ADD A, [XY]`): only the source of B changes.

### Datapath Routing & Peripheral Control

| Instruction Group  | B-input Source               | Shift MUX (D7)                           | Result goes to       |
| ------------------ | ---------------------------- | ---------------------------------------- | -------------------- |
| ALU Math / Logic   | Data bus                     | Ignored                                  | A (through the mux)  |
| Compare (CP)       | Data bus                     | Ignored                                  | Nowhere, only flags  |
| INC A / DEC A      | The IR's low byte (`0x00`)   | Ignored                                  | A (through the mux)  |
| SHR A              | Disconnected                 | `SHR_IN0` = 0                            | Data bus, then A     |
| ROR A              | Disconnected                 | `SHR_IN0`, set by the microcode if C = 1 | Data bus, then A     |
| MOV A, reg         | Disconnected                 | Ignored                                  | Main Data Bus (Bypass) |

`INC A` and `DEC A` add the IR's low byte, which the assembler always leaves at `0x00` (it's a limitation in `planning/issues.md`). For `ROR`, there's no wire from the C flag to the shifter: C is part of the control unit's address, so the microcode sets `SHR_IN0` only when C = 1.

## Status Flag Generation Logic

| Flag | Name     | Hardware Derivation               | Formula                                           |
| ---- | -------- | --------------------------------- | ------------------------------------------------- |
| Z    | Zero     | Cascaded NOR/AND zero-detect tree | $Z = \overline{Y_0 \lor Y_1 \lor \dots \lor Y_7}$ |
| C    | Carry    | Carry-out pin of MSB adder stage  | $C = C_{out7}$                                    |
| N    | Negative | Most Significant Bit of result    | $N = Y_7$                                         |
| V    | Overflow | Overflow pin of MSB adder stage   | $V = V_{7}$                                       |

C and V go through a 74157 before the outputs, with `nSHR_OE` as its select. Normally it passes the 74382's carry and overflow, but while the shifter is on it passes A[0] (the bit shifted out) and 0, so `SHR` and `ROR` load C = A[0] and V = 0.

After a subtraction (and `CP`), C = 1 means there was no borrow (A >= B, unsigned), because the 74382 doesn't subtract, it does A + NOT(B) + 1. That's what `JC` and `JNC` see after a `CP`.

The flags are always being output, but the Status Register decides which ones load: the arithmetic operations and `CP` load all 4, the logic operations (`AND`, `OR`, `XOR`) only Z and N, so C and V keep their value, and the shifts only C and V (see `statreg.md`).

## Timing

The 74173s load on the rising clock edge. The ALU and the flag logic are combinational, so during an ALU operation the result and the flags are ready before the edge, and on that edge A loads the result and the Status Register loads the flags at the same time.

## Verification

- `digital/tests/ALU_tests.txt`: loading A with `A_LD` and with `nA_LD`, every function of the 74382 with its flags (with and without carry in, C = 1 meaning no borrow), the result going back into A, and the shift with C = A[0] and V = 0.
- `digital/tests/check_cpu.py`: every program runs in `CPU.dig` and the emulator at the same time, and A and the flags are compared in every cycle.

## Physical TTL Mapping

| Part                         | Chip                         | Quantity |
| ---------------------------- | ---------------------------- | -------- |
| ALU                          | 74382                        | 2        |
| Accumulator                  | 74173                        | 2        |
| Accumulator input mux        | 74257                        | 2        |
| Buffers (A and the shifter)  | 74245                        | 2        |
| C and V mux                  | 74157                        | 1        |
| Zero detect                  | 7402 (4 gates) + 7421 (1 of its 2 gates) | 1 each |
| Load (`A_LD` AND `nA_LD`)    | 7408 (1 of its 4 gates)      | 1        |

That's 12 chips. The free gates of the 7408 and the 7421 could be shared with other modules on the breadboard.
