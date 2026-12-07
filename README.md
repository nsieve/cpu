# 8-bit CPU

An 8-bit CPU designed from scratch to be built from 74HC logic chips.

<img src="notes/Attachments/block_diagram.svg" alt="Block diagram" width="700" />

The design is complete and verified in simulation. The next step is building it on breadboards and testing it on an FPGA.

## About the Project

This isn't a textbook design: it's how I managed to think about a CPU under real constraints (chip count, breadboard size, etc). Most of the decisions came from mistakes I made along the way, but in the end it proved to work.

This project is also my Bachelor's Thesis, so this repository holds everything in order to document it.

## Motivation

> What I cannot create, I do not understand. — Richard Feynman

I've always been fascinated by how computers work, and I could never wrap my head around how this almost alien-like technology was built by humans. So in 2025, when I took my first Digital Electronics class, I started going deeper and deeper into the world of microarchitecture.

What started as "what is a logic gate?" and "how do you build an adder?" has led me, step by step, to several CPU designs, this one being the most personal.

I couldn't have done this without the many people I've watched and the books I've read along the way. I want to thank [mattbatwings](https://github.com/mattbatwings), who inspired me to build my first computer in Minecraft, and [Ben Eater](https://github.com/beneater), who showed me how these computers can be brought to life on breadboards.

Having built these, I still can't say I "know about computers". If anything, every step showed me how little I know, far more than I could have imagined when I started. But instead of discouraging me, that's what keeps me going. These projects gave me a foundation to build on, and a passion I would never have found if I hadn't gone looking for it on my own. Maybe that's part of what being alive is about: there's always something more to understand.

## Overview

| Feature      | SFD-8                                                                                             |
| ------------ | ------------------------------------------------------------------------------------------------- |
| Data bus     | 8-bit                                                                                             |
| Address bus  | 16-bit (64 KB)                                                                                    |
| Architecture | Von Neumann, accumulator-based                                                                    |
| Instructions | 109, in 29 of the 32 opcodes using sub-opcodes                                                    |
| Cycles       | 2.3 per instruction on average (2.28 running `primes.asm`, 2.35 running `fibonacci.asm`), most instructions take just 2 |
| Control unit | Microprogrammed: 45 control bits on three 16-bit EPROMs, up to 16 microsteps per instruction      |
| Memory       | 47.75 KB of RAM (1 KB of it for the framebuffer), 16 KB of ROM and 256 bytes of memory-mapped I/O |
| I/O          | Keyboard, 8 LEDs and an SPI port (a MAX7219 7-segment display for now, an OLED later)             |
| Chips        | 84 logic chips in the simulation so far, plus RAM, ROM and the three EPROMs                       |
| Simulation   | [Digital](https://github.com/hneemann/Digital)                                                    |

The SFD-8 is an accumulator machine: the [ALU](notes/hardware-design/alu.md) always takes A as one operand and puts the result back into A. Every instruction is a 16-bit word read straight from the ROM, and its opcode, together with the microstep and the flags, addresses the three EPROMs of the [Control Unit](notes/hardware-design/controlunit.md), which give the control signals for each step ([Instruction Decoding](notes/opcodes%26microinstructions/instructiondecoding.md)). The PC is incremented in the same step the instruction does its work, so most instructions finish in just 2 cycles ([Fetch-Execute Overlap](notes/design-decisions/fetch-execute-overlap.md)). Everything moves over an 8-bit data bus and a 16-bit address bus, and the [Address Decoder](notes/hardware-design/address_decoder.md) picks RAM, ROM or I/O depending on the address ([Memory Map](notes/hardware-design/memory_map.md)).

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
| [Timing](notes/hardware-design/timing.md)                      | The whole CPU in time: the two clock halves, the fastest clock, what to measure | Done |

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

Running it:

- [Running It](notes/running.md): the tools you need, how to generate the microcode, assemble a program and simulate it, and where everything is in the repo

## Use of AI

The CPU's architecture, circuits, instruction set and microcode are my own design. I used AI (Claude) as a tool for the parts outside the project's focus: writing and maintaining the assembler and other software tooling, helping track down bugs, and turning my explanations of each module into cleaner, better-structured documentation.

## License

[MIT](LICENSE.md)
