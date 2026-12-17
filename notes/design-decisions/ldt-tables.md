# Tables in the ROM (`LDT` and the Split IR Load)

### The Problem

The ROM is 16 bits wide, and its data lines only go to the IR. The data bus is 8 bits and only connects to the RAM and the MMIO. So the CPU could fetch instructions from the ROM, but a program had no way to read data from it: fonts, images, lookup tables (like a table of squares for multiplying), text.

The only way to have constant data was to write it into the code as immediates, a `MOV` and an `ST` for every byte, which copied the whole table into RAM before using it. That's 2 words of ROM for every byte of the table, and RAM that the table keeps using after that.

### Options I Had

- A 74245 between the ROM's low byte and the data bus, and a control bit to enable it. Then a normal `LD` from a ROM address would work. But it's one more chip just for this.
- Use the IR, with no new hardware. The IR already receives words from the ROM, and its low byte can already go to the data bus (`nIRD_OE`, for the immediates). So an instruction can load a ROM word into the IR and then put its low byte on the data bus. The problem is that the IR's high byte is the opcode, and the opcode is part of the Control Unit's address. If the whole word loads, the Control Unit sees a different instruction in the middle of this one.
  - The first version of the idea got around it by giving every table word the same high byte as the instruction itself (`0xF8`). Then loading the whole word doesn't change the opcode.
  - The other way is to load only the IR's low byte, which needs the IR's load signal split in two.

### The Solution Now: `LDT` and a Separate Load for Each Byte of the IR

The IR is two 74377, one per byte, and they used to share one load signal (`nIR_LD`). Now each one has its own: `nIRH_LD` for the high byte (the opcode) and `nIRL_LD` for the low byte. A fetch sets both, so for every other instruction nothing changed.

`LDT A, XY` (`0x1F` sub-op 0) reads the low byte of the ROM word at XY into A:

| Step | What happens                                                                 |
| ---- | ---------------------------------------------------------------------------- |
| 0    | the fetch: `MEM_RD`, `nIRH_LD`, `nIRL_LD`                                    |
| 1    | XY on the address bus, and only the IR's low byte loads (`nIRL_LD`). PC + 1  |
| 2    | the IR's low byte goes to the data bus (`nIRD_OE`) and A loads it            |

The high byte of the IR doesn't load in step 1, so the Control Unit keeps seeing `LDT`'s opcode until the instruction ends. And since the high byte of the table word is never loaded, it can be anything: `LDT` works with any word in the ROM, not only with words that have the right opcode in them. That's what the same-opcode trick couldn't do. If XY pointed to a word with another high byte (a wrong address, or a table written by hand), the Control Unit would jump to some other instruction's step 2. It also couldn't work with two versions of `LDT`, because a table word can only hold one of their opcodes.

`LDT A, XY+` (`0x1F` sub-op 2) does the same and increments XY at the end of step 2, to read a table byte after byte (like the other auto-increments, see `isa-additions.md`). Its sub-op is 2, so step 2 loads A with `nA_LD` instead of `REG_LD`, which would load C (register 2).

Both take 3 cycles. XY has to point into the ROM (`0xC000-0xFFFF`).

### The `.TABLE` Directive

The assembler's `.TABLE` writes one byte per word, in the low byte. For example:

```
FONT:
    .TABLE 0x3C, 0x42, 0x42, 0x3C
```

It still writes `0xF8` (`LDT A, XY`'s opcode) in the high byte, from the first version of the idea. With the split load that doesn't matter anymore, but it doesn't hurt either.

### What It Costs

One more control bit (the IR's load split in two), and no chips: the two 74377 were already separate, only their load inputs aren't tied together anymore.

The cost in the programs is that a table only uses half of every ROM word, because the high byte can't reach the data bus. The ROM has 16K words, which is plenty for the tables I have in mind.
