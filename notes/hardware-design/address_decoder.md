# Address Decoder

## Overview

The address decoder is a module which (as the name says) decodes the chip selects of each memory module. In order to understand it work, let's see the memory map of the CPU, which will clarify what it actually does:

| Address Range   | Size     | Module         | Active Signal |
| --------------- | -------- | -------------- | ------------- |
| `0x0000-0xBEFF` | 47.75 KB | RAM            | `\RAM_CS`     |
| `0xBF00-0xBFFF` | 256 B    | MMIO registers | `\MMIO_CS`    |
| `0xC000-0xFFFF` | 16 KB    | Firmware ROM   | `\ROM_CS`     |

Its only job is to make sure that, when the address is on each address range, the specific active signal of each memory module activates, which since it's active low, goes to zero. The MMIO registers inside their block and the RAM conventions are in `memory_map.md`.

<img src="../Attachments/addr_decoder_block.svg" alt="Address Decoder Block Diagram" width="700" />

## Hardware Architecture

| Pin        | Bits | Direction | Active | Function                                          |
| ---------- | ---- | --------- | ------ | ------------------------------------------------- |
| `A_IN`     | 16   | in        | -      | the address bus (only `A8-A15` are used)          |
| `nRAM_CS`  | 1    | out       | low    | the RAM is selected (`0x0000-0xBEFF`)             |
| `nMMIO_CS` | 1    | out       | low    | the MMIO registers are selected (`0xBF00-0xBFFF`) |
| `nROM_CS`  | 1    | out       | low    | the ROM is selected (`0xC000-0xFFFF`)             |

It has no control signals: it's pure combinational logic, so the chip selects follow the address bus all the time. What decides if a chip actually gets read or written are the strobes (`nMEM_RD` and `nMEM_WR`), which are gated with the clock in `nMEM.dig` (see `design-decisions/memory-strobes.md`).

<img src="../Attachments/addr_dec_dig.png" alt="Address decoder" width="500" />

### How It Works

Only the high byte of the address (`A8-A15`) matters here, and with a 7430 (an 8-input NAND) and a 7400 I get the 3 chip selects:

- ROM (`0xC000-0xFFFF`): it's the only range where A15 and A14 are both 1, so `\ROM_CS` is just a NAND of A15 and A14 (gate 1 of the 7400).
- MMIO (`0xBF00-0xBFFF`): the high byte has to be exactly `0xBF` = `1011 1111`, so A15 = 1, A14 = 0 and A13-A8 = 1. The 7430 only outputs a 0 when its 8 inputs are 1, so it gets A15, A13-A8, and A14 inverted. The inverter is gate 2 of the 7400 with both inputs on A14 (a NAND with its inputs together is a NOT).
- RAM (`0x0000-0xBEFF`, everything else): the RAM is selected when neither of the other two is. Since both are active low, that means `\ROM_CS` and `\MMIO_CS` are both 1, and a NAND of them (gate 4 of the 7400) gives a 0 exactly then.

This way only one chip select can be active for any address: the ROM and the MMIO need A14 at different values, and the RAM is only selected when the other two aren't. Gate 3 of the 7400 is free (inputs to ground), and the low byte isn't decoded here because the MMIO module decodes `A0-A2` by itself.

## Timing

The chip selects change whenever the address does, so a new address and its chip select settle in the first half of the step, while the clock is high and the strobes are still off. The decoder is 3 gates deep for the RAM (NAND, 7430, NAND): 33 ns typical and 62 ns worst case. It's part of the longest path of the first half, which ends with the RAM's chip select being stable before a write starts (more in `timing.md`).

Because only one chip select can be active at a time, two memories can never drive the data bus together, even while the address is still settling.

## Verification

- `digital/tests/ADDR_DEC_tests.txt`: all 256 values of the high byte, each one with exactly one chip select active, and the low byte not mattering (every low byte at the edges of each region).
- `digital/tests/check_cpu.py`: every program runs in `CPU.dig` and in the emulator at the same time, so every read and write goes to the right memory, and the RAM, the LEDs and the MAX7219 digits are compared at the end.

More about the tests in `verification.md`.

## Physical TTL Mapping

| Part                                     | Chip                    | Quantity |
| ---------------------------------------- | ----------------------- | -------- |
| MMIO select (8-input NAND)               | 7430                    | 1        |
| ROM select, the A14 inverter, RAM select | 7400 (3 of its 4 gates) | 1        |

That's 2 chips, and gate 3 of the 7400 could be shared with another module.
