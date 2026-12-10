# Instruction Decoding

## Overview

Every instruction is a 16-bit word, read straight from the program ROM into the IR (the direct jumps and calls are two words, see below). The IR is two 8-bit registers, and each half goes to a different place:

- The high byte `[15:8]` is the opcode. It goes to the control unit all the time, and together with the micro-step and the flags it's the address of the three EPROMs, which give the control bits of every step.
- The low byte `[7:0]` can go to the data bus (an immediate) or to the low byte of the address bus (a zero-page address, or the low byte of a jump target), through one 74245 each. Most of the time it doesn't go anywhere.

Some of the bits also go straight to the register file, to pick which register loads and which one outputs.

<img src="../Attachments/instdec_block.svg" alt="Instruction Decoding" width="700" />

## The Fields

| Bits      | Field          | Goes to                                                                  |
| --------- | -------------- | ------------------------------------------------------------------------ |
| `[15:11]` | base opcode    | the control unit                                                         |
| `[10:8]`  | subOp, or Rdst | the control unit, and the register file's load decoder (and the source mux) |
| `[7:5]`   | Rsrc           | the register file's output decoder, through the source mux               |
| `[7:0]`   | the low byte   | the data bus (`nIRD_OE`) or the low byte of the address bus (`nIRA_OE`)  |

The registers are numbered like this, in Rdst and in Rsrc:

| A | B | C | D | E | F | X | Y |
| - | - | - | - | - | - | - | - |
| 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |

The fields overlap: `[7:5]` is also the top of the low byte. So an instruction can have a source register or an immediate, but not both. The instructions with an immediate take their register from `[10:8]` instead.

### The Opcode and the SubOp

At first I planned the opcode to be only the 5 bits of `[15:11]`, and `[10:8]` to be the destination register. But the control unit gets the whole high byte, `[10:8]` included, so for the control unit every instruction really has an 8-bit opcode. A lot of instructions don't need a destination register, and for those, `[10:8]` can pick one of 8 different instructions under the same 5-bit opcode. That's the subOp, and it's how 29 opcodes hold 109 instructions.

It's used for:

- The conditions of the conditional jumps, calls and returns (`0x19`-`0x1C`): 0 = C, 1 = NC, 2 = Z, 3 = NZ, 4 = N, 5 = NN, 6 = V, 7 = NV.
- The ALU operations (`0x0C`-`0x0F`): 0 ADD, 1 ADC, 2 SUB, 3 SBC, 4 AND, 5 OR, 6 XOR, 7 CP.
- Groups of instructions that don't use a register: the MAR and XY (`0x02`), the jumps and calls (`0x1D`), the SP (`0x1E`), and `LDT`, `RET`, the flags and `HALT` (`0x1F`).
- `MOV MARL, REG` and `MOV MARH, REG` (`0x03`), which only need a source register.

The catch is that `[10:8]` always goes to the load decoder too. If an instruction with a subOp used `REG_LD`, it would load the register numbered by its subOp. That's why the ALU operations load A with `nA_LD`, which doesn't go through the decoder (see `hardware-design/alu.md`). It's also used on purpose: `MOV X, SPH` and `MOV Y, SPL` have subOps 6 and 7, which are also the numbers of X and Y, so `REG_LD` loads the right register.

### The Registers

`[10:8]` goes to the load decoder (a 74138), which loads the register in Rdst when `REG_LD` is on. `[7:5]` goes to the output decoder (another 74138), which puts the register in Rsrc on the data bus when `REG_OE` is on. So a `MOV B, C` doesn't need anything else: Rsrc puts C on the data bus and Rdst loads it into B, in the same step.

When an instruction doesn't use a register, the decoders still see those bits, but `REG_LD` and `REG_OE` are off, so nothing loads and the bus stays clean.

There's a mux in front of the output decoder (the source mux, a 74157): with `SRC_SEL = 1` the output decoder reads `[10:8]` instead of `[7:5]`. Only `ST Imm, REG` uses it, because the whole low byte is the zero-page address, so its register has to be in `[10:8]` (see `design-decisions/st-zeropage.md`).

### The Low Byte

- An immediate: `nIRD_OE` puts it on the data bus (`MOV REG, Imm`, `ADD A, Imm`, `MOV MARL, Imm`, ...).
- A zero-page address: `nIRA_OE` puts it on the low byte of the address bus, and the address buffers force the high byte to `0x00` (`LD REG, Imm`, `ST Imm, REG`, `ADD A, [Imm]`).
- In the direct jumps and calls, word 1's low byte is the high byte of the target, which goes into the jump register through the data bus. Word 2's low byte is the low byte of the target, which goes on the address bus, next to the jump register (see `hardware-design/jump_register.md`).
- `LDT` loads only the low byte, with a byte of a table in the ROM (see `hardware-design/instregister.md`).

## Instruction Formats

| Format                | Example                         | `[15:11]`     | `[10:8]`          | `[7:0]`                                  |
| --------------------- | ------------------------------- | ------------- | ----------------- | ---------------------------------------- |
| Two registers         | `MOV B, C`                      | `0x01`        | Rdst              | Rsrc in `[7:5]`, the rest ignored        |
| Register, immediate   | `MOV B, 0x12`                   | `0x00`        | Rdst              | the immediate                            |
| Zero page             | `LD B, 0x20`, `ST 0x20, B`      | `0x04`, `0x07` | the register     | the address                              |
| Load from memory      | `LD B, XY`, `POP B`             | `0x06`, `0x0B` | Rdst             | ignored                                  |
| Store to memory       | `ST XY, B`, `PUSH B`            | `0x09`, `0x0A` | ignored          | Rsrc in `[7:5]`                          |
| ALU                   | `ADD A, B`, `ADD A, 0x05`, `ADD A, [0x20]`, `ADD A, [XY]` | `0x0C`-`0x0F` | the operation | Rsrc in `[7:5]`, the immediate, the address, or ignored |
| SubOp group           | `INC XY`, `MOV SP, MAR`, `RET`, `HALT` | `0x02`, `0x1D`-`0x1F` | the subOp | ignored (`ST XY+` and `ST MAR+` have Rsrc in `[7:5]`) |
| Conditional, indirect | `JZ XY`, `RETZ`                 | `0x1C`, `0x19` | the condition    | ignored                                  |
| Direct jump or call (2 words) | `JMP label`, `JZ label`, `CALLZ label` | `0x1D`, `0x1B`, `0x1A` | the subOp or the condition | word 1: the high byte of the target, word 2: the low byte |

The direct jumps and calls repeat the whole opcode in word 2, so the control unit sees the same opcode while it runs the rest of the instruction. More about why they're two words in `design-decisions/jumps.md`.

The opcode, subOp and cycles of every instruction are in `isa.md`, and what each step does in `instructionset_extended.md`.
