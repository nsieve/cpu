# 8-bit CPU

An 8-bit CPU designed from scratch to be built from 74HC logic chips.

<img src="notes/Attachments/block_diagram.svg" alt="Block diagram" width="700" />

The design is complete and verified in simulation. Next step is building in breadboards and testing it in an FPGA.

## About the Project

This isn't a textbook design, it's how I managed to think about a CPU under real constraints (chip count, breadboard size, etc). It was a mix of decisions most of which came from mistakes I made along the way, but in the end it proved to work.

This project is also my Bachelor's Thesis, so this repository holds everything in order to document it.

## Motivation

> What I cannot create, I do not understand.
>
> — Richard Feynman

I've always been fascinated by how computers work, and I could never wrap my head around how this almost alien-like technology was built by humans. So in 2025, when I took my first Digital Electronics class, I started going deeper and deeper into the world of microarchitecture.

What started as "what is a logic gate?" and "how do you build an adder?" has led me, step by step, to several CPU designs, this one being the most personal.

I couldn't have done this without the many people I've watched and the books I've read along the way. I want to thank [mattbatwings](https://github.com/mattbatwings), who inspired me to build my first computer in Minecraft, and [Ben Eater](https://github.com/beneater), who showed me how these computers can be brought to life on breadboards.

Having built these, I still can't say I "know about computers". If anything, every step showed me how little I know, far more than I could have imagined when I started. But instead of discouraging me, that's what keeps me going. These projects gave me a foundation to build on, and a passion I would never have found if I hadn't gone looking for it on my own. Maybe that's part of what being alive is about: there's always something more to understand.

## Highlights

- 8-bit data bus, 16-bit address bus (64 KB of memory)
- Von Neumann, accumulator-based architecture
- 109 instructions in 29 of the 32 opcodes, using sub-opcodes (the other 3 opcodes are still free)
- Microprogrammed control unit: 45 control bits on three 16-bit EPROMs, up to 16 microsteps per instruction
- Most instructions take 2 cycles, because the fetch of the next instruction overlaps with the execution of the current one
- 47.75 KB of RAM (1 KB of it for the framebuffer), 16 KB of ROM and 256 bytes of memory-mapped I/O
- I/O: keyboard, 8 LEDs and an SPI port (a MAX7219 7-segment display for now, an OLED later)
- 84 logic chips in the simulation so far (plus RAM, ROM and the three EPROMs)
- Designed and simulated in [Digital](https://github.com/hneemann/Digital), and being built on breadboards

## Architecture

Every instruction is a 16-bit word stored in the ROM. In the first cycle, the Program Counter puts its address on the address bus and the word is loaded into the Instruction Register. The upper byte of the instruction (the opcode), the step of the Micro-Program Counter and the four flags together form the address of the three EPROMs of the Control Unit, and the bits they output are the control signals for that step. In the second cycle the PC is incremented while the instruction executes, and most instructions finish right there.

Data moves over an 8-bit data bus, shared by the register file, the ALU, memory, the flags, the lower byte of the instruction (for immediates) and the 8-bit halves of the PC, the MAR and the Stack Pointer. Addresses go over a 16-bit address bus, which can be driven by the PC, the MAR, the XY register pair, the Stack Pointer, or the lower byte of the instruction (with the upper byte forced to `0x00` for the zero page). The Address Decoder looks at the address and enables the RAM, the ROM or the MMIO.

The ALU always works with the accumulator: one operand is A, the other one is a register or an immediate, and the result goes back into A.

The main modules are:

- Clock: three 555 timers for manual and automatic clock (only on the breadboard)
- Program Counter: 16-bit, addresses the whole 64 KB
- Instruction Register: 16-bit, loaded straight from the program ROM
- Micro-Program Counter: 4-bit counter that steps through each microinstruction
- Control Unit: three EPROMs holding the microcode
- ALU: 8-bit, does ADD, ADC, SUB, SBC, AND, OR, XOR and shifts, with registers and immediates
- Register File: the accumulator plus 7 registers, 2 of which (X and Y) work together as a 16-bit pointer
- Status Register: holds the Z, C, N and V flags
- Stack Pointer: 16-bit, grows down from wherever the program puts it (`0xBAFF` in my programs, right below the framebuffer)
- Memory Address Register: 16-bit up/down counter used to address memory
- Address Decoder and MMIO: select RAM, ROM or I/O depending on the address

## Documentation

| Module                                                         | Description                                               | Status  |
| -------------------------------------------------------------- | --------------------------------------------------------- | :-----: |
| [Program Counter](notes/hardware-design/program_counter.md)    | 16-bit PC and its reset circuit                           |  Done   |
| [Stack Pointer](notes/hardware-design/stack_pointer.md)        | 16-bit SP, push and pop                                   |  Done   |
| [Memory Address Register](notes/hardware-design/mar.md)        | 16-bit up/down counter                                    |  Done   |
| [Status Register](notes/hardware-design/statreg.md)            | Z, C, N and V flags                                       |  Done   |
| [ALU](notes/hardware-design/alu.md)                            | 8-bit ALU with two 74382                                  | Partial |
| [Register File](notes/hardware-design/regfile.md)              | Accumulator, 7 registers and the XY pair                  | Partial |
| [Address Decoder](notes/hardware-design/address_decoder.md)    | Chip selects for each memory region                       | Partial |
| [Reset](notes/hardware-design/reset.md)                        | Synchronized reset button, PC and Control Unit reset      |  Done   |
| [Instruction Register](notes/hardware-design/instregister.md)  | 16-bit IR                                                 |  Done   |
| [Control Unit](notes/hardware-design/controlunit.md)           | Microcode EPROMs and the micro-PC                         |  Done   |
| [Address Buffers](notes/hardware-design/address_buffers.md)    | Hardwired `0x00` (zero page) and `0xC000` (reset vector)  |  Done   |
| [Jump Register](notes/hardware-design/jump_register.md)        | High byte of a direct jump's target                       | Partial |
| MMIO                                                           | Memory-mapped I/O registers                               |  To do  |

Instruction set:

- [Instruction Set Architecture](notes/opcodes%26microinstructions/isa.md): every instruction, its opcode, cycles and flags
- [Instruction Decoding](notes/opcodes%26microinstructions/instructiondecoding.md): how the 16-bit instruction word is split
- [Control Bits](notes/opcodes%26microinstructions/controlbits.md): what each of the 45 control bits does (generated)
- [Instruction Set (Extended)](notes/opcodes%26microinstructions/instructionset_extended.md): the control bits of every instruction in every microstep (generated)
- [Memory Map](notes/hardware-design/memory_map.md)

Design decisions:

- [Instruction Set Redesign](notes/design-decisions/instruction-set-redesign.md)
- [ST Zero-Page Source Register](notes/design-decisions/st-zeropage.md)
- [ALU Operations as Sub-Opcodes (Direct A Load)](notes/design-decisions/alu-subops.md)
- [Fetch-Execute Overlap](notes/design-decisions/fetch-execute-overlap.md)
- [Direct Jumps](notes/design-decisions/jumps.md)
- [74191 Load Synchronization](notes/design-decisions/74191-loadsync.md)
- [Gating the Memory Strobes with the Clock](notes/design-decisions/memory-strobes.md)
- [Interrupts (and Why I Removed Them)](notes/design-decisions/interrupts.md)

Testing:

- [Verification](notes/verification.md): the emulator, the tests of every instruction and module, and the cycle-by-cycle check of the circuit

## Repository Structure

```
digital/                  Digital simulation, one .dig file per module (CPU.dig is the top level)
  discarded/              old versions of modules I replaced
  tests/                  module tests, and the check of CPU.dig against the emulator
notes/
  hardware-design/        one doc per module
  opcodes&microinstructions/
                          instruction set, decoding and control bits
  design-decisions/       problems I ran into and why I solved them the way I did
  planning/               to-do list, known issues, ideas and sources
  Attachments/            images used in the docs
programs/
  assembler.py            assembler for SFD-8 programs
  crom_programmer.py      generates the microcode for the control unit EPROMs
  gen_docs.py             generates the control bits and microcode docs from crom_programmer.py
  emulator.py             cycle-exact emulator that runs the real microcode
  tests/                  tests of every instruction, the microcode files and the programs
  main.asm                self-checking test (jumps, ST zp, free slots)
  max7219_test.asm        shows 12345 and 54321 on the 7-segment display
  fibonacci.asm           32-bit Fibonacci on the 8-digit display
  primes.asm              prime numbers with the Sieve of Eratosthenes
  keyboard_test.asm       shows the code of each key pressed
  lib/max7219.asm         MAX7219 driver: SPI, init and decimal numbers (SHOW_DEC, SHOW_DEC32)
```

## Running It

You need [Digital](https://github.com/hneemann/Digital) and Python 3.

1. Generate the microcode: running `python crom_programmer.py` inside `programs/` creates `eprom1.hex`, `eprom2.hex` and `eprom3.hex`. After changing the microcode, `python gen_docs.py` regenerates `controlbits.md` and `instructionset_extended.md`, and warns if `isa.md` doesn't match the microcode.
2. Assemble a program: `python assembler.py main.asm` creates `main.hex`.
3. Load the files into the ROMs. Digital keeps the contents inside the `.dig` files, so this is only needed after changing the microcode or the program: in `CTRLUNIT.dig`, load `eprom1.hex`, `eprom2.hex` and `eprom3.hex` into `1ROM`, `2ROM` and `3ROM`, and in `CPU.dig`, load `main.hex` into the program EEPROM (right-click the component, edit its data and load the file).
4. Open `digital/CPU.dig` and start the simulation. `CLK_SEL` switches between the automatic clock and the manual one.
5. To run a program without Digital, `python emulator.py primes.asm` runs it on the emulator, and `python -m unittest discover -s tests` checks every instruction. The tests of the circuits are in `digital/tests/` and need Java (see [Verification](notes/verification.md)).

## Status

The whole datapath works in the simulation, and every instruction has its microcode. What's left is mostly fixing and documenting, not building.

- [x] All datapath modules built in Digital
- [x] Microcode for every instruction
- [x] Assembler
- [ ] Fix the known bugs (see [issues](notes/planning/issues.md))
- [x] Test every instruction
- [ ] Document every module
- [ ] Map the remaining generic gates to real chips
- [ ] Build it on breadboards (started)
- [ ] Make the whole design in VHDL

## Use of AI

The CPU's architecture, circuits, instruction set and microcode are my own design. I used AI (Claude) as a tool for the parts outside the project's focus: writing and maintaining the assembler and other software tooling, helping track down bugs, and turning my explanations of each module into cleaner, better-structured documentation. Commits where AI was involved are marked as co-authored.

## Acknowledgments

I also want to mention [Fadil](https://github.com/Fadil-1), from whom I got the idea to use an SPI OLED, and whose CPU showed me that it is possible to build an actual potent computer in breadboards.

## License

[MIT](LICENSE.md)
