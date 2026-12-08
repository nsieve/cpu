# Docs Audit

Temporary (2026-10-25, updated 2026-10-31, README part on 2026-12-07, everything re-checked on 2026-12-08): delete it once everything here is fixed or decided. Fixed items get removed.

Every doc in `notes/` and the README, checked against the `.dig` files, `crom_programmer.py` and the assembler. Nothing was changed. Each item says what the doc says, what the circuit or the code does, and how it could be fixed. The kinds are:

- Wrong: it says something the circuit or the code doesn't do
- Outdated: it was true before a change
- Missing: something that should be there and isn't
- Unclear: it's not wrong, but it's easy to misread
- Cleanup: leftovers (broken links and such)

The last part is a table with the sections of `doc-template.md` that each module doc has.

## Summary

It started with about 70 items. On 2026-10-31 these were fixed: the broken links, the PC's `nPCL_OE`/`nPCH_OE`, the `mar.md` typo, the reset of A-F, the SP's start address and PUSH timing, the README's memory map and I/O, and everything the `CPU.dig` fixes of 2026-10-30 solved (the shifter junction and the `MEM_RD` gating).

On 2026-12-08 everything was checked again, after the ISA additions of 2026-11-07 (split flag and IR loads, `nA_LD`, the ALU buffer removed, shift into carry, `J_REG`). The module tests (`digital/tests/run_module_tests.py`) and `programs/tests` all pass, and `gen_docs.py` changes nothing, so the `.dig` files, the microcode and the generated docs agree with each other. What changed:

- Fixed by the ISA changes: the `SHR_IN0` description in `crom_programmer.py` / `controlbits.md`, the ROR row in `alu.md` (the microcode sets `SHR_IN0` only when C = 1, so bit 7 really is the old C), `Cin = X` for the logic operations (they don't load C and V anymore, so it doesn't matter), the `to-do.md` pseudo-instructions line, and the free slots in `ideas.md` (the list is gone).
- New problems the changes made: `alu.md` still has the ALU buffer to the data bus that was removed. (`statreg.md` and `instregister.md` had the old `nFL_LD` and `nIR_LD`, fixed on 2026-12-08.)

These are the ones worth fixing next, because they say something the CPU doesn't do:

- `mar.md`: it says the MAR isn't programmer-visible (programs use it directly), that it's needed for 16-bit jumps (the direct ones use `J_REG` now) and lists a `JCC MAR` that doesn't exist.
- `alu.md`: the accumulator has 2 output buffers, not 3, and the ALU result has no buffer to the data bus anymore.
- `instructiondecoding.md`: the table still has the examples from before the redesign (`ADD R1, R2` with any destination, `INC R1`, `PUSH` with Rdst, 1-word `JZ 0x80`).

Fine as they are: `isa.md`, `instregister.md` (the tests check the table), the two generated docs, `controlunit.md`, `address_decoder.md`, `memory_map.md`, `jump_register.md`, `interrupts.md` and `instruction-set-redesign.md`. `st-zeropage.md` and `fetch-execute-overlap.md` only have a syntax detail each.

Verification is missing from every module doc except `jump_register.md`, but that one's easy now: each module has a test file in `digital/tests/` (`MODULE_tests.txt`, all passing), so each doc can point to it and to `verification.md`.

The README was checked on 2026-12-07, after the rewrite. Nothing to fix:

- The Overview table: 109 instructions in 29 opcodes (the `isa.md` table), 45 control bits on three EPROMs, up to 16 microsteps (the 74163), and the memory sizes (`memory_map.md`).
- 84 logic chips: the 74xx chips in every subcircuit of `CPU.dig`, counted once per instance. The 7 generic gates in `CPU.dig`, `MAR.dig` and `SP.dig` aren't in that number yet, and the real count, with gates shared between modules, will be lower.
- 2.3 cycles per instruction on average: what the emulator gives running `primes.asm` (2.28) and `fibonacci.asm` (2.35).
- Every link and the block diagram point to files that exist.

Not audited yet, because they came after this audit: `running.md` (the steps are the old Running It, checked on 2026-12-07), `design-decisions/alu-subops.md` and `design-decisions/memory-strobes.md`. `hardware-design/timing.md` was checked on 2026-12-07 against the microcode (the 88 different control words, and step 0 being the same word for every opcode and flag), but not the gating table and the delays.

## Hardware Design

### address_buffers.md

Everything matches `addr_buffer.dig` (3 74245, the values, the enables, `AB_L` passing straight through).

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Missing | Control Signals | - | `nRST` and `nHBA_OE` must never be low at the same time: both buffers would drive the high byte (`0xC0` and `0x00`). In the CPU it can't happen, because during the reset the control ROMs are off and the pull-up keeps `nHBA_OE` high. In Digital, the module tests found that a short like that at start-up leaves the simulation stuck | add a line about it |

### address_decoder.md

It matches `ADDR_DEC.dig` (the 3 equations, gate 3 of the 7400 free). Missing only the template sections (see the table at the end).

### alu.md

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Wrong | Overview, "Output path" | the ALU output also goes to a buffer that outputs to the data bus | That 74245 (and `nALU_OE`) was removed on 2026-11-07 (`alu-subops.md`). The result only goes into A, through the 74257 | "Connected to the second input of the mux in front of the accumulator (`A_SEL = 1`). It never goes to the data bus" |
| Wrong | Overview, "Accumulator output" | the accumulator goes to 3 buffers: normal output, shift right, and roll right through carry | There are 2 buffers, both from the accumulator: A itself (`A_OE`) and the shifter (`nSHR_OE`). ROR uses the same shifter as SHR, with `SHR_IN0` as bit 7 | "2 buffers to the data bus: A itself (`A_OE`) and A shifted right (`nSHR_OE`), which SHR and ROR share" |
| Wrong | Datapath Routing, Output Bus Source column | the source of the ALU operations is the 74382 outputs | The result goes into A, it never goes to the bus (same as the first row) | rename the column to "Result goes to" and write "A (through the 74257)" |
| Outdated | 74382 table | ADI, CPI, ANI | The ISA calls them `ADD A, Imm`, `CP A, Imm`, `AND A, Imm` (old mnemonics) | rename |
| Unclear | Datapath Routing, INC/DEC row | B-input source: force 0 | Nothing forces it: the IR puts its low byte on the data bus (`nIRD_OE`), and the assembler leaves it at `0x00` (`issues.md` has it as a limitation) | "the IR's low byte (0x00)" |
| Unclear | Datapath Routing, ROR row | Shift MUX (D7) driven to `C_FLAG` | Right in effect, but there's no wire from C: bit 7 is `SHR_IN0`, and the microcode sets it only when C = 1 (C is part of the microcode address) | "`SHR_IN0`, set by the microcode when C = 1" |
| Missing | Flags | - | After a subtraction (and CP), C = 1 means no borrow (A >= B unsigned), because the 74382 does A + NOT(B) + 1. That's what `JC`/`JNC` see | add it |
| Missing | Flags | - | The logic operations (AND, OR, XOR) only load Z and N (`nFLZN_LD`), C and V keep their value. The arithmetic ones and CP load all 4 | add it |
| Missing | whole doc | - | The accumulator (two 74173, cleared by `RST`), the 74257 input mux (`A_SEL`), A loading with `A_LD` (from the register file's decoder) or `nA_LD` (the ALU operations, straight from the control unit), `A_LD`/`A_OE` being active low, a pin table and a chip table | template sections 1, 3 and 6 |

### regfile.md

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Outdated | second paragraph | `[7:5]` goes to the source decoder | Since the `ST zp` change, a 74157 in front of the source decoder picks `[7:5]` or `[10:8]` with `SRC_SEL` | mention the mux (it's explained in `st-zeropage.md`) |
| Missing | XY | - | X and Y load asynchronously (74191), so their load is ORed with CLK (the 7432), like the MAR and SP (`74191-loadsync.md`) | add it |
| Missing | whole doc | - | `RST` clears B-F (the 74173 reset pins) but not X and Y. The two 74138 decoders with `REG_LD_EN`/`REG_OE_EN`, and the pins | template sections 1, 3, 4 and 6 |
| Unclear | ICs Logic | the 74191 pairs use 2 74245 | It's 2 per register: X and Y each have one 74245 to the data bus and one to the address bus (4 in total) | "two each" |

### controlunit.md

Everything matches `CTRLUNIT.dig` and the microcode (the address bits, the 74163 with its synchronous clear, `nMPC_RST` AND `nRST`, the ROMs off during reset with every line pulled to its inactive level, HALT through ENP/ENT, 45 control bits, and the strobes gated in `nMEM.dig`).

### instregister.md

Fixed on 2026-12-08 (the split load, `LDT`, the second word of the direct jumps). It matches `IR.dig` and the microcode. Missing only Verification.

### jump_register.md

It matches `J_REG.dig` and the microcode. Missing only the screenshot (to-do).

### mar.md

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Wrong | Overview | without the MAR the CPU couldn't do 16-bit jumps | The direct jumps use `J_REG` and the IR, and `JMP XY` uses XY. The MAR is for `JMP MAR`, `CALL MAR` and `RET` | say which jumps use it |
| Wrong | Overview (second paragraph) and Design Justifications (last section) | the MAR isn't programmer-visible, the CPU uses it automatically, also for pseudoinstructions | Programs load and use it directly (`MOV MARL/MARH`, `LD`/`ST MAR`, `INC`/`DEC MAR`, `JMP`/`CALL MAR`). What's automatic is that `RET` overwrites it, and that's a native instruction, not a pseudoinstruction | rewrite both: it's programmer-visible, but it isn't a register-file register (it can't be a source or a destination of `MOV R1, R2`, and it has no path to the data bus) |
| Wrong | Operations | `JCC MAR` uses `nMAR_OE` | There's no `JCC MAR` (`issues.md`). `nMAR_OE` is used by `LD`/`ST MAR` (and `MAR+`), `JMP MAR`, `CALL MAR`, `MOV SP, MAR`, and the last step of `RET` and `RETcc` | replace the row with those |
| Missing | Operations | - | `LD REG, MAR+` and `ST MAR+, REG` use `nMAR_OE` + `nMAR_INC`. `RET` and `RETcc` load MARL and MARH from the stack, and `MOV MAR, SP` from the SP, so the MAR is lost after them | add them |
| Wrong | Timing | the outputs only change on the rising edge | That's true when it counts. The load is asynchronous (74191), ORed with CLK, so a load happens while CLK is low (`74191-loadsync.md`, `MAR_tests.txt`) | add the load |
| Missing | whole doc | - | The 2 generic OR gates of the load (a 7432 on the breadboard), and a chip table | template section 6 |

### program_counter.md

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Unclear | Control Signals | `PC_OE`: drives the PC onto the address bus | `PC_OE` = 1 takes the PC off the address bus (it drives it by default), so the row says the opposite of what a 1 does, even with the note | "1 = the PC stops driving the address bus" |
| Missing | Operations | (empty heading) | - | fill it in or remove it |
| Missing | whole doc | - | A chip table: 4 74161, 4 74245, and one gate each of a 7408 and a 7432 | template section 6 |

### stack_pointer.md

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Wrong | Timing | the 74191 only changes on the rising edge | That's the counting. The load (`MOV SP, MAR` / `MOV SP, XY`, from the address bus) is asynchronous, ORed with CLK, so it happens while CLK is low (`74191-loadsync.md`) | add the load |
| Unclear | PUSH (1 cycle), POP (2 cycles) | 1 and 2 cycles | Those are the steps after the fetch. With the fetch, like `isa.md` counts them, it's 2 and 3 | say "steps", or 2 and 3 cycles |
| Missing | whole doc | - | A chip table (4 74191, 4 74245, and the generic OR of the load, a 7432 on the breadboard) | template section 6 |

### statreg.md

Fixed on 2026-12-08 (the split load, the two 74173, the bit order, no reset). It matches `STATUS_REG.dig` and the microcode.

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Missing | whole doc | - | A chip table (74157, 2 74173, 74245) | template section 6 |

### reset.md

Everything else matches: the 7474 synchronizer (the module test checks the press, the hold, the release and a short press), the PC gates, the control unit, and the table of inactive EPROM words.

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Outdated | Idea: Power-on Reset | it's only an idea, and "I'm not sure I want it" | It was decided on 2026-11-08 (`to-do.md`). And in `CPU.dig` the button is already ANDed with Digital's Reset component, which keeps `RST_IN` low while the simulation starts, so the simulation already resets itself at power-on | rename it to "Power-on Reset", drop the last paragraph, and say the RC + 74HC14 does on the breadboard what Digital's Reset does in the simulation |

### memory_map.md

It matches `ADDR_DEC.dig`, `MMIO.dig` and how the programs use the RAM.

## Instruction Set

### isa.md

The table is checked by `programs/tests/test_microcode.py`: every opcode slot is there, and the opcodes, subOps and cycles match the microcode and the assembler. The notes and the pseudo-instructions are right too.

### instructiondecoding.md

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Wrong | table, Dual Register | `ADD R1, R2`, Rdst = target | The ALU operations always write A, and since 2026-11-07 their `[10:8]` is the operation (0 ADD ... 7 CP), not a register: A loads with `nA_LD`, which skips the register file's decoder. The dual-register instruction with a free destination is `MOV R1, R2` | `MOV R1, R2` here, and a new row for the ALU operations: `ADD A, R2`, `[10:8]` = the operation, `[7:5]` = Rsrc (or `[7:0]` = Imm / zero-page address) |
| Wrong | table, Single-Register | `INC R1`, `PUSH R2`, Rdst = target | `INC` only exists for A, XY, MAR and SP. `PUSH` takes its register from `[7:5]` (Rsrc), `POP` from `[10:8]` (Rdst) | `POP R1` (Rdst) and `PUSH R2` (Rsrc) |
| Outdated | table, Conditional Jump | `JZ 0x80`, Imm = target address | Since the redesign the direct jumps are 2 words: word 1 has the high byte of the target in `[7:0]`, word 2 the low byte (`jumps.md`). There's also `JCC XY`, with no immediate | update the row, and add `JCC XY` |
| Unclear | table, No-operand | `NOP`, `HALT` use the 8-bit opcode | `NOP` is a pseudo-instruction (`MOV A, A`, opcode `0x01`) | use `HALT` and `RET` |
| Missing | bit encoding | - | `ST Imm, REG` takes its register from `[10:8]` (through the `SRC_SEL` mux), because `[7:5]` are part of the zero-page address. And the zero-page instructions use `[7:0]` as the address | add a zero-page row (`LD REG, Imm` / `ST Imm, REG`) |
| Missing | first paragraphs | IRLB outputs to the data bus | It can also go to the address bus (`nIRA_OE`, zero page and the last step of the direct jumps) | add it |
| Missing | third paragraph | the sub-ops are used by the instructions without registers, the conditional jumps and the MAR | Since 2026-11-07 the ALU operations use them too (`alu-subops.md`) | add them |

### controlbits.md and instructionset_extended.md

Generated, and up to date.

## Design Decisions

`instruction-set-redesign.md`, `interrupts.md` and `st-zeropage.md` (apart from the syntax detail) match the circuits and the microcode.

### 74191-loadsync.md

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Outdated | second paragraph | the 74191 is used in two places, XY and the SP | Also the MAR (four 74191, with the same OR gates on the loads) | add the MAR |
| Unclear | the solution | it loads on the falling edge of the clock | With the OR, the load is on during the whole low half of the cycle: the register follows its input from the falling edge, and keeps what was there at the next rising edge. The module tests show it: if the data changes while the load is on, the register follows | "it loads while CLK is low, and keeps the value it had at the rising edge" |

### alu-subops.md

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Unclear | last section | removing the ALU buffer left the CPU with 43 control bits | True on that day, but `J_REG` added `nJ_LD` and `nJ_OE` after, so it's 45 now | "43 control bits at the time (45 now, with `J_REG`)" |

### jumps.md

The cycles, opcodes and conditions match the microcode, and the `J_REG` part is up to date.

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Outdated | The Problem (third point), The Solution | an interrupt in the middle of the 3-instruction jump would lose the MAR | It was a good reason at the time, but the interrupts were removed since | a short note pointing to `interrupts.md` |
| Unclear | The Solution | "since it's treated as two instructions, the microsteps are less", and later "since it is treated as 1 instruction" | It's one instruction made of two words | "one instruction in two words" |

### fetch-execute-overlap.md

Everything matches (step 1 always has `PC_INC`, the exceptions, the cycles).

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Unclear | comparison table | `LD reg, [XY]` | The assembler syntax is `LD REG, XY` (with brackets it doesn't assemble) | `LD reg, XY` |

### st-zeropage.md

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Unclear | The Problem, The Solution Now | `LD Imm, REG` | The syntax is `LD REG, Imm` (destination first), like in `isa.md` | swap them |

## Planning

### to-do.md

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Cleanup | Docs | check the AND row of the ALU core table | The AND row in `alu.md` says S = 110, which is what the microcode does | delete the line |

### issues.md

Up to date: since the jump register, only `RET` and `RETcc` lose the MAR, and the row says so.

`ideas.md`, `sources.md` and `doc-template.md`: nothing to check.

### verification.md

It matches the tools.

## Template Sections per Module

The 6 sections of `doc-template.md`: overview and pinouts, architecture, control signals, timing, verification, physical TTL mapping. "Yes" means it's there, "part" that it's there but incomplete or with errors (see above), "no" that it's missing.

| Module doc | Overview | Pinouts | Architecture | Control | Timing | Verification | TTL mapping |
| ---------- | :------: | :-----: | :----------: | :-----: | :----: | :----------: | :---------: |
| `program_counter.md` | yes | no | yes | part | yes | no | no |
| `stack_pointer.md` | yes | no | yes | yes | part | no | no |
| `mar.md` | part | no | yes | part | part | no | no |
| `statreg.md` | yes | no | yes | yes | yes | no | no |
| `alu.md` | part | no | yes | part | no | no | part |
| `regfile.md` | part | no | part | no | no | no | part |
| `address_decoder.md` | yes | part | yes | - | no | no | part |
| `address_buffers.md` | yes | yes | yes | yes | no | no | yes |
| `instregister.md` | yes | part | yes | yes | yes | no | yes |
| `controlunit.md` | yes | yes | yes | yes | yes | no | yes |
| `reset.md` | yes | yes | yes | yes | yes | no | yes |
| `jump_register.md` | yes | yes | part (no screenshot) | yes | yes | yes | yes |
| MMIO | no doc yet | | | | | | |

Verification is missing everywhere except `jump_register.md`, but now it's an easy one: every module has its test file in `digital/tests/` (`MODULE_tests.txt`, all passing), so each doc can point to it and to `verification.md`. Most docs also lack a pin table, which `digital/tests/` can help with too: the header line of each test file lists every pin of the module.
