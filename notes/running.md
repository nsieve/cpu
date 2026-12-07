# Running It

How to run the SFD-8 yourself: the tools you need, how to go from the microcode and a program to a running simulation, and where everything is in the repo.

## Tools

- [Digital](https://github.com/hneemann/Digital) v0.31 is the version the `.dig` files were made with. A newer one should open them, but if something looks broken, go back to that one.
- Python 3, for the assembler, the microcode generator, the emulator and the tests.
- Java, only for the circuit tests in `digital/tests/`. They look for `Digital.jar` in `~/Applications/Digital/`, or wherever `DIGITAL_JAR` points.

## From Microcode to a Running Program

1. Generate the microcode: running `python crom_programmer.py` inside `programs/` creates `eprom1.hex`, `eprom2.hex` and `eprom3.hex`. After changing the microcode, `python gen_docs.py` regenerates `controlbits.md` and `instructionset_extended.md`, and warns if `isa.md` doesn't match the microcode.
2. Assemble a program: `python assembler.py main.asm` creates `main.hex`.
3. Load the files into the ROMs. Digital keeps the contents inside the `.dig` files, so this is only needed after changing the microcode or the program: in `CTRLUNIT.dig`, load `eprom1.hex`, `eprom2.hex` and `eprom3.hex` into `1ROM`, `2ROM` and `3ROM`, and in `CPU.dig`, load `main.hex` into the program EEPROM (right-click the component, edit its data and load the file).
4. Open `digital/CPU.dig` and start the simulation. `CLK_SEL` switches between the automatic clock and the manual one.
5. To run a program without Digital, `python emulator.py primes.asm` runs it on the emulator, and `python -m unittest discover -s tests` checks every instruction. The tests of the circuits are in `digital/tests/` and need Java (see [Verification](verification.md)).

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
