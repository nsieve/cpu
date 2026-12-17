# The Last ISA Additions (and the Jump Register)

### Why Freeze the ISA

Grouping the ALU operations into sub-opcodes (see `alu-subops.md`) freed a lot of whole opcodes at once. Around the same time I was getting ready for the VHDL port, which has to match the emulator cycle by cycle. Changing the ISA after the port would mean changing the microcode, the assembler, the emulator, the tests, `CPU.dig` and the VHDL all over again.

So I decided to freeze the ISA once, before the port: add every idea that only needed microcode, plus two cheap hardware changes (the shift into carry and the jump register), and then stop. Filling the free opcodes costs nothing, because the EPROMs already have a word for every address, used or not.

Everything in this doc came out of that round:

| Addition                           | Opcodes                             | Hardware                   |
| ---------------------------------- | ----------------------------------- | -------------------------- |
| ALU with memory operands           | `0x0E` (zero page), `0x0F` (`[XY]`) | none                       |
| Auto-increments                    | `0x10`, `0x11`, `0x02` sub-op 6 and 7 | none                     |
| `CALLcc` and `RETcc`               | `0x1A`, `0x19`                      | none                       |
| `PUSH XY` and `POP XY`             | pseudo-instructions                 | none                       |
| Shift into carry                   | (`SHR` and `ROR` changed)           | a 74157 in the ALU         |
| Jump register                      | (the direct jumps changed)          | a 74574 and an OR gate     |

### ALU With Memory Operands

I'd seen that other CPUs have ALU instructions that read their operand straight from memory, and I wondered if not having them was a limitation of the SFD-8, one that made programs take more instructions and more cycles. It was: adding a byte from memory to A took two instructions and used up a register.

```
LD B, XY        ; 2 cycles
ADD A, B        ; 2 cycles
```

After the grouping, each ALU opcode is one kind of operand with the operation as the sub-op: `0x0C` a register, `0x0D` an immediate. Adding two more opcodes for the memory operands finishes the pattern, and all 8 operations get them at once:

| Opcode | Operand                    | Example          |
| ------ | -------------------------- | ---------------- |
| `0x0C` | a register (`[7:5]`)       | `ADD A, B`       |
| `0x0D` | an immediate (`[7:0]`)     | `ADD A, 0x20`    |
| `0x0E` | a byte of the zero page    | `ADD A, [0x20]`  |
| `0x0F` | the byte at XY             | `ADD A, [XY]`    |

Now `ADD A, [XY]` is 1 instruction and 2 cycles, and B stays free. It needs no hardware: the zero-page and XY addressing already existed for `LD`, and the result goes into A with `nA_LD`, like every other ALU operation.

The brackets are there because `SUB A, 0x20` already means the number 0x20, so the memory version needs a different syntax: `SUB A, [0x20]`. They only mean memory in the ALU instructions. `LD` and `ST` didn't change, because for them a bare number has always meant the zero page (`LD A, 0x20`).

### Auto-Increments

To fill or copy memory (like the framebuffer for the OLED), every byte was a store and an increment:

```
ST XY, A        ; 2 cycles
INC XY          ; 2 cycles
```

Now it's `ST XY+, A`, 2 cycles in total. The increment is free because XY only counts on the clock edge at the end of the step, after the access is done, so the store still uses the address from before. The same works for the MAR, and for loads:

| Instruction    | Opcode          | Does                                  |
| -------------- | --------------- | ------------------------------------- |
| `ST XY+, REG`  | `0x02` sub-op 6 | store at XY, then XY + 1              |
| `ST MAR+, REG` | `0x02` sub-op 7 | store at the MAR, then MAR + 1        |
| `LD REG, XY+`  | `0x10`          | load from XY, then XY + 1             |
| `LD REG, MAR+` | `0x11`          | load from the MAR, then MAR + 1       |

The stores fit in free sub-ops of `0x02`, because they don't write a register, so `[10:8]` can be the sub-op. The loads couldn't go there: the register they load comes from `[10:8]` (the load decoder always reads it, see `alu-subops.md`), so they needed whole opcodes, and after the grouping there were some free.

Having it on both pointers means a block copy can read with one and write with the other:

```
loop:
    LD A, XY+       ; 2 cycles
    ST MAR+, A      ; 2 cycles
    DEC B
    JNZ loop
```

Before, the first two lines were four instructions and 8 cycles.

`LD REG, XY+` only works with A-F, because X and Y can't load while XY counts. The assembler rejects `LD X, XY+` and `LD Y, XY+`.

### `CALLcc` and `RETcc`

Mainly, these are here because there were free opcodes. The flags are already part of the EPROM address, so a conditional version of any instruction is just different words in the EPROMs, with no extra logic. The jumps already had the condition as their sub-op, so the calls and returns got the same 8 conditions, with the same names (`CALLZ label`, `RETNC`).

I think they can be useful in some cases, but I'm not sure yet how much my programs will use them. What they save, for example returning from a function when Z is set:

| Code               | Words | Cycles if it returns | Cycles if it doesn't |
| ------------------ | :---: | :------------------: | :------------------: |
| `JNZ skip` + `RET` |   3   |          8           |          4           |
| `RETZ`             |   1   |          5           |          2           |

And calling only when Z is set:

| Code                      | Words | Cycles if it calls | Cycles if it doesn't |
| ------------------------- | :---: | :----------------: | :------------------: |
| `JNZ skip` + `CALL label` |   4   |         9          |          4           |
| `CALLZ label`             |   2   |         6          |          3           |

### `PUSH XY` and `POP XY` Are Only Pseudo-Instructions

The assembler turns `PUSH XY` into `PUSH X` + `PUSH Y` (4 cycles), and `POP XY` into `POP Y` + `POP X` (6 cycles). Making them real instructions would cost very different amounts:

- A real `PUSH XY` needs no hardware. The source mux (`SRC_SEL`, see `st-zeropage.md`) already lets the output decoder read the register from `[10:8]` instead of `[7:5]`. With X in `[7:5]` and Y in `[10:8]`, step 1 pushes X and step 2 pushes Y with `SRC_SEL` on. `PUSH` ignores its sub-op, so one of its sub-ops could hold it. It would take 3 cycles instead of 4.
- A real `POP XY` needs hardware. The load decoder only ever reads `[10:8]`, with no mux in front of it, so one instruction can only load one register. It would need a 74157 in front of the load decoder, one of the 3 unused control bits to switch it to `[7:5]` for the second load, and its own opcode (the EPROMs can't see `[7:5]`, so it can't share `0x0B` with `POP`). It would take 4 cycles instead of 6.

None of that was worth it. None of my programs use `PUSH` or `POP` so far, a real `PUSH XY` next to a pseudo `POP XY` would be a strange pair just to save one cycle, and either one would reopen the ISA right before the VHDL port.

### Shift Into Carry

`SHR` and `ROR` didn't update the carry, so the bit shifted out of A was lost. Without it there's no fast shift-and-add multiplication, which the Mandelbrot demo needs (see `planning/ideas.md`), and no way to shift a number bigger than a byte.

The fix is a 74157 in the ALU, in front of C and V, with `nSHR_OE` as its select. `nSHR_OE` is the signal that already puts A shifted right on the data bus, so while a shift is happening, the 74157 passes A[0] (the bit that falls out) and 0 instead of the 74382's carry and overflow, and the shifts load them with `nFLCV_LD`. It needs no new control bit, only one chip. More about it in `hardware-design/alu.md`.

Now `SHR A` puts the old bit 0 in C, and `ROR A` rotates through the carry: the old C goes into bit 7 and the old bit 0 into C. So `SHR` on the high byte and then `ROR` on the low byte shifts 16 bits right.

### The Jump Register

The direct jumps and calls (`JMP label`, `JCC label`, `CALL label`, `CALLcc label`) are 2 words, and the high byte of the target has to wait somewhere while word 2 is fetched. They used to park the target in the MAR, which had two problems:

- Whatever was in the MAR was lost after every direct jump or call, so a pointer in the MAR didn't survive a loop. In the block copy above, `JNZ loop` would overwrite the MAR that `ST MAR+` is writing with.
- The low byte had to be copied into MARL too, which cost one extra cycle.

`J_REG` is a register only for that high byte. In the last step it drives the high byte of the address bus, the IR drives the low byte, and the PC loads the address. How it works step by step is in `jumps.md` and `hardware-design/jump_register.md`.

| Instruction    | Before        | With `J_REG`  |
| -------------- | :-----------: | :-----------: |
| `JMP label`    | 5             | 4             |
| `JCC label`    | 5 / 3         | 4 / 3         |
| `CALL label`   | 7             | 6             |
| `CALLcc label` | 7 / 3         | 6 / 3         |

Now the MAR is only lost after `RET` and `RETcc`, which still pop the return address through it.

It's a 74574 with its clock ORed with `nJ_LD`. I chose it because it was the easiest way to do the register part with one chip: it has tri-state outputs, so it can drive the address bus without a buffer, even if it needs a 7432 gate next to it because it has no load enable. Two 74173s (like the registers) or a 74377 and a 74245 (like the IR) would also work, with 2 chips and no gated clock. It isn't an important decision, so if the prices make one of the others better when I buy the parts, I'll change it.

It added two control bits, `nJ_LD` and `nJ_OE`, which brought the CPU to 45.

### What's Left Free

The whole opcodes `0x12-0x14`, `0x03` sub-op 2-7, `0x1D` sub-op 6-7, `0x1E` sub-op 5 and `0x1F` sub-op 3 and 4. If one of them gets executed, it works as a NOP. The full list of instructions is in `opcodes&microinstructions/isa.md`.
