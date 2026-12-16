# Docs Audit

Temporary (2026-10-25, updated 2026-10-31, README part on 2026-12-07, everything re-checked on 2026-12-08, fixes on 2026-12-12): delete it once everything here is fixed or decided. Fixed items get removed.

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
- New problems the changes made: `statreg.md`, `instregister.md` and `alu.md` had the old signals and the removed ALU buffer (fixed on 2026-12-08), and `verification.md` still described `ROR`, `POPF` and the logic operations' C and V as known bugs (fixed on 2026-12-12).

On 2026-12-12 these were fixed: the `nRST`/`nHBA_OE` note in `address_buffers.md`, the `PC_OE` row and the Operations of `program_counter.md`, the load timing and the steps of `stack_pointer.md`, the power-on reset in `reset.md`, the details in the design decisions, and the old bugs in `verification.md`.

Nothing left says something the CPU doesn't do. What's left is missing sections and chip tables.

Fine as they are: `isa.md` (the tests check the table), `instructiondecoding.md`, `instregister.md`, `mar.md`, the two generated docs, `controlunit.md`, `address_decoder.md`, `memory_map.md`, `jump_register.md`, `interrupts.md`, `instruction-set-redesign.md`, `address_buffers.md`, `reset.md`, `verification.md` and every design-decisions doc.

Verification is missing from every module doc except `jump_register.md`, `alu.md` and `regfile.md`, but that one's easy now: each module has a test file in `digital/tests/` (`MODULE_tests.txt`, all passing), so each doc can point to it and to `verification.md`.

The README was checked on 2026-12-07, after the rewrite. Nothing to fix:

- The Overview table: 109 instructions in 29 opcodes (the `isa.md` table), 45 control bits on three EPROMs, up to 16 microsteps (the 74163), and the memory sizes (`memory_map.md`).
- 84 logic chips: the 74xx chips in every subcircuit of `CPU.dig`, counted once per instance. The 7 generic gates in `CPU.dig`, `MAR.dig` and `SP.dig` aren't in that number yet, and the real count, with gates shared between modules, will be lower.
- 2.3 cycles per instruction on average: what the emulator gives running `primes.asm` (2.28) and `fibonacci.asm` (2.35).
- Every link and the block diagram point to files that exist.

Not audited yet, because they came after this audit: `running.md` (the steps are the old Running It, checked on 2026-12-07), `design-decisions/alu-subops.md` and `design-decisions/memory-strobes.md`. `hardware-design/timing.md` was checked on 2026-12-07 against the microcode (the 88 different control words, and step 0 being the same word for every opcode and flag), but not the gating table and the delays.

## Hardware Design

### address_buffers.md

Everything matches `addr_buffer.dig` (3 74245, the values, the enables, `AB_L` passing straight through). Missing only Timing and Verification.

### address_decoder.md

It matches `ADDR_DEC.dig` (the 3 equations, gate 3 of the 7400 free). Missing only the template sections (see the table at the end).

### alu.md

Rewritten on 2026-12-08: the 2 buffers, no ALU buffer to the bus, the mnemonics, INC/DEC and ROR, the flags (no borrow, logic operations only load Z and N), the accumulator and the load AND, a pin table, a block diagram (`notes/diagrams/alu.py`), the circuit exported from `ALU.dig`, Timing, Verification and the chip table. The old `alu_abs.png` and `alu_ics.png` were deleted.

### regfile.md

Rewritten on 2026-12-12: the decoders and their enables (with the 7404 that could go), the source mux, B-F with their reset, X and Y with the counter chain, the 4 buffers, the asynchronous load ORed with CLK, a pin table, the operations, Timing, Verification, the chip table, a block diagram (`notes/diagrams/regfile.py`) and the circuit exported from `RFILE.dig` (the old `rfile.png` was deleted). It matches `RFILE.dig` and the microcode.

### controlunit.md

Everything matches `CTRLUNIT.dig` and the microcode (the address bits, the 74163 with its synchronous clear, `nMPC_RST` AND `nRST`, the ROMs off during reset with every line pulled to its inactive level, HALT through ENP/ENT, 45 control bits, and the strobes gated in `nMEM.dig`).

### instregister.md

Fixed on 2026-12-08 (the split load, `LDT`, the second word of the direct jumps). It matches `IR.dig` and the microcode. Missing only Verification.

### jump_register.md

It matches `J_REG.dig` and the microcode. Missing only the screenshot (to-do).

### mar.md

Fixed on 2026-12-08 (what uses it, programmer-visible, the operations, the asynchronous load, the chip table). It matches `MAR.dig` and the microcode. Missing only Pinouts and Verification.

### program_counter.md

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Missing | whole doc | - | A chip table: 4 74161, 4 74245, and one gate each of a 7408 and a 7432 | template section 6 |

### stack_pointer.md

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Missing | whole doc | - | A chip table (4 74191, 4 74245, and the generic OR of the load, a 7432 on the breadboard) | template section 6 |

### statreg.md

Fixed on 2026-12-08 (the split load, the two 74173, the bit order, no reset). It matches `STATUS_REG.dig` and the microcode.

| Kind | Where | It says | The circuit / code | Fix |
| ---- | ----- | ------- | ------------------ | --- |
| Missing | whole doc | - | A chip table (74157, 2 74173, 74245) | template section 6 |

### reset.md

Everything matches: the 7474 synchronizer (the module test checks the press, the hold, the release and a short press), the PC gates, the control unit, the table of inactive EPROM words, and the power-on reset (fixed on 2026-12-12). Missing only Verification.

### memory_map.md

It matches `ADDR_DEC.dig`, `MMIO.dig` and how the programs use the RAM.

## Instruction Set

### isa.md

The table is checked by `programs/tests/test_microcode.py`: every opcode slot is there, and the opcodes, subOps and cycles match the microcode and the assembler. The notes and the pseudo-instructions are right too.

### instructiondecoding.md

Rewritten on 2026-12-10: the fields, the subOps (with the ALU operations), the registers and the source mux, the low byte going to the address bus too, an instruction formats table with the current encoding (2-word direct jumps, zero page, stores with Rsrc), and a new diagram (`notes/diagrams/instdec.py`).

### controlbits.md and instructionset_extended.md

Generated, and up to date.

## Design Decisions

All of them match the circuits and the microcode. The details in `74191-loadsync.md` (the MAR, and how the load works), `alu-subops.md` (45 control bits now), `jumps.md` (the interrupts note, one instruction in two words), `fetch-execute-overlap.md` and `st-zeropage.md` (the syntax) were fixed on 2026-12-12.

## Planning

### issues.md

Up to date: since the jump register, only `RET` and `RETcc` lose the MAR, and the row says so.

`ideas.md`, `sources.md` and `doc-template.md`: nothing to check.

### verification.md

Up to date since 2026-12-12 (the old bugs are gone).

## Template Sections per Module

The 6 sections of `doc-template.md`: overview and pinouts, architecture, control signals, timing, verification, physical TTL mapping. "Yes" means it's there, "part" that it's there but incomplete or with errors (see above), "no" that it's missing.

| Module doc | Overview | Pinouts | Architecture | Control | Timing | Verification | TTL mapping |
| ---------- | :------: | :-----: | :----------: | :-----: | :----: | :----------: | :---------: |
| `program_counter.md` | yes | no | yes | yes | yes | no | no |
| `stack_pointer.md` | yes | no | yes | yes | yes | no | no |
| `mar.md` | yes | no | yes | yes | yes | no | yes |
| `statreg.md` | yes | no | yes | yes | yes | no | no |
| `alu.md` | yes | yes | yes | yes | yes | yes | yes |
| `regfile.md` | yes | yes | yes | yes | yes | yes | yes |
| `address_decoder.md` | yes | part | yes | - | no | no | part |
| `address_buffers.md` | yes | yes | yes | yes | no | no | yes |
| `instregister.md` | yes | part | yes | yes | yes | no | yes |
| `controlunit.md` | yes | yes | yes | yes | yes | no | yes |
| `reset.md` | yes | yes | yes | yes | yes | no | yes |
| `jump_register.md` | yes | yes | part (no screenshot) | yes | yes | yes | yes |
| MMIO | no doc yet | | | | | | |

Verification is missing everywhere except `jump_register.md`, `alu.md` and `regfile.md`, but now it's an easy one: every module has its test file in `digital/tests/` (`MODULE_tests.txt`, all passing), so each doc can point to it and to `verification.md`. Most docs also lack a pin table, which `digital/tests/` can help with too: the header line of each test file lists every pin of the module.
