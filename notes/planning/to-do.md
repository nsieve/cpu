# To-Do

Everything left before the SFD-8 is done for now, so that the only things left are the VHDL port (which I do in parallel) and the breadboard build. When something gets done, delete it from here (git keeps the history).

## Decisions

These can still change the hardware, so they go first.

- the OLED level shifter (74LVC125 or 74LVC245 at 3.3 V)
- the final RAM and ROM chips (AS6C1008 and two AT28C256 for now)
- whether the real MAX7219 module goes on the breadboard

## Hardware

In Digital.

- map the 7 generic gates in `CPU.dig`, `MAR.dig` and `SP.dig` to real chips
- PS/2 keyboard: two 74HC164 shift in the 11-bit frame on the PS/2 clock, a 74HC161 counts the bits and sets the key-waiting bit at `0xBF01`, reading `0xBF00` gives the scancode. Digital has no PS/2 keyboard, so it also needs a small model that sends the frames
- SPI hardware shifter: 74HC165 + 74HC161 + gates, 1 bit per CPU clock
- timer: a 74HC590 at `0xBF04` (read only), free running on its own oscillator (a 4th 555)
- power-on reset: RC + 74HC14 in front of `RST_IN`, see `reset.md`
- no stop button (the clock's manual mode already pauses the CPU)
- draw the clock (the three 555s) as a schematic

## Software

- binary files for a real programmer: one per EPROM for the microcode, and the program split into a high-byte and a low-byte file for the two AT28C256 (right now everything is in Digital's hex format)
- the emulator and `check_cpu.py` for the new I/O: PS/2 scancodes, the SPI shifter, the timer
- a scancode-to-ASCII table (with `.TABLE` and `LDT`) and `keyboard_test.asm` on the PS/2 interface
- the MAX7219 driver on the SPI shifter, and the OLED driver
- more complex pseudoinstructions (maybe split into single-instruction and multi-instruction ones)

## Docs

- the items left in `docs-audit.md`
- a design-decisions doc for the new instructions: the ALU with memory (and the brackets), the auto-increments, `CALLcc` / `RETcc`, why `POP XY` is only a pseudo-instruction, the shift into carry (the 74157) and the jump register (2 chips so the direct jumps don't need the MAR)
- a screenshot of `J_REG.dig` for `jump_register.md`
- the template sections the module docs are missing: pinouts, verification (pointing to `digital/tests/`) and physical TTL mapping. The table at the end of `docs-audit.md` says which doc lacks what
- finish the program counter doc
- rewrite the instruction decoding to make it easier to understand
- check the AND row of the ALU core table (it says S = 110 now, which is what the microcode does)
- a block diagram of the register file (if possible)
- new docs: the MMIO, the clock, the PS/2 keyboard, the SPI shifter and the timer
- a design-decisions doc for the I/O choices (PS/2 shifted in by hardware, the SPI shifter, the timer instead of the stop button)
- `reset.md`: the power-on reset is decided now, not an idea anymore
- `instregister.md` and `statreg.md` with the split loads (and in `statreg.md`, the pushed byte is now `0000VCNZ`, C and N swapped compared to the microcode address), and a design-decisions doc for `LDT` and the split IR load (why the opcode can't change in the middle of an instruction)
- design-decisions docs for past changes:
	- the memory map: RAM first (for the zero page) instead of ROM first, and the address decoder redesign
	- the power-on race conditions
	- the old PC and SP versions in `digital/discarded/` (less important)
- README: the SFD-8 isn't my thesis anymore, the block diagram (from my drawing) and the status list
- fill in the placeholders in `picking-back-up.md`

## Cleanup

- delete `docs-audit.md` once everything in it is fixed
- `issues.md` with only the limitations left
- every test passing (`programs/tests`, `digital/tests/run_module_tests.py`, `digital/tests/check_cpu.py`)
- (once most documentation is finished) change the folder system to have each module its own folder with the notes, images and its real hardware implementation, datasheets, etc.
