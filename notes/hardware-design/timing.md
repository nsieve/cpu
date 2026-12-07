# Timing

How the whole CPU behaves in time on real chips: what has to settle in each half of the clock, how fast the clock can go, what happens around the rising edge, and what to fix or measure before trusting the breadboard.

Everything here comes from the netlists of the `.dig` files and from datasheets. Nothing was measured, so every number is something to confirm with a scope, not a result. The delays are for 74HC at 4.5 V and 25 °C, as typical / maximum.

Each module doc has a Timing section about that module alone. This one is about how they all fit together. The why behind the two main fixes, gating the strobes and the 74191 loads with the clock, is in `design-decisions/memory-strobes.md` and `design-decisions/74191-loadsync.md`.

## The Two Halves of the Clock

The registers load on the rising edge, but the CPU is not purely edge-triggered. The EPROM outputs are not latched, so after every rising edge the control bits change one after another for a while, and anything level-sensitive would react to that. The design solves it by gating everything level-sensitive with the clock, so it can only act while `CLK` is low:

| What | How it's gated | When it acts |
| ---- | -------------- | ------------ |
| `nMEM_RD`, `nMEM_WR` | `NAND(nCLK, MEM_x)` in `nMEM.dig` | low half |
| Load of X, Y, the MAR and the SP (74191, asynchronous `/PL`) | `OR(load, CLK)` | transparent for the whole low half |
| Clock of `J_REG` (74574) | `OR(nJ_LD, CLK)` | its rising edge is the clock's rising edge, one gate later |
| Clock of the MMIO registers (74377) | `OR(nMMIO_CS, nMEM_WR)` | rises when the write ends |
| Keyboard buffers (`KB_EN`, `KBST_RD`) | `OR(nMEM_RD, Yn)` | low half |

So there's one rule the whole design depends on:

- While `CLK` is high, the control bits, the bus drivers and the address decoder settle. Nothing else happens.
- While `CLK` is low, the memory is read or written, the 74191s load, and the ALU works on what the memory gives.

Every gate in that table only works if its control bit holds still while `CLK` is low, and that's what the high half is for: the EPROMs get all of it to settle, and then don't change until the next rising edge. `J_REG` shows what happens otherwise: if `nJ_LD` went high while `CLK` is low, its OR would make a rising edge in the middle of the step, and the 74574 would load (more in `jump_register.md`).

This also covers the 74191's own rule for counting. Their `/CE` and `U/D` inputs come straight from the EPROMs, and the Philips/Nexperia datasheet only allows `/CE` to go from low to high while the clock is high, and `U/D` to change while `/CE` or the clock is high. (National's datasheet says they can change at any clock level, so it depends on the manufacturer.) Chaining them with `/RC` into the next `/CE` and a shared clock is the datasheet's own method.

If the high half is too short, the control bits are still changing when the strobes open, and then:

- the RAM gets written at the wrong address, or while the old address still selects it
- a 74191 loads garbage (its load is asynchronous, a 20 ns pulse is enough)
- `J_REG` or an MMIO register gets an extra clock edge
- a keyboard read strobe that shouldn't be there clears the ready flag, and the key is lost

A purely edge-triggered CPU would just compute a wrong value when the clock is too fast. This one does things it wasn't told to do, so a single runt pulse on the clock is enough to break a running program.

## What the Control Unit Sees in Each Step

The address of the EPROMs is the opcode (the IR), the micro-PC and the flags, and all three are registers that change on the rising edge. So the control bits of a step always come from what those registers held when the step started:

- The IR only gets the new instruction at the end of step 0, so during the fetch the control unit still sees the previous opcode and the previous flags. That's why step 0 has to be the same for everything: in the microcode it's one single control word for every opcode and every combination of flags.
- A step sees the flags as they were when it started: the ones set by an earlier step or by the instruction before, never the ones being computed in that same step. A conditional jump or call tests the flags of the instruction before it.
- After every rising edge the EPROM outputs glitch for up to their access time while they settle. For the registers that load on the edge it doesn't matter, they only look at their control bits at the next edge, but it's the reason everything level-sensitive is gated (the table above, and `controlunit.md`).

## Delays Used

| Chip | Path | Typical | Maximum |
| ---- | ---- | :-----: | :-----: |
| 74HC163 (micro-PC) | clock to Q | 20 ns | 37 ns |
| 74HC173 | clock to Q | 20 ns | 35 ns |
| 74HC173 | output enable | 19 ns | 30 ns |
| 74HC173 | setup: data 12 ns, enable 20 ns. Hold: data 1 ns, enable 0 ns | | |
| 74HC377 | setup: data 12 ns, enable 12 ns. Hold: data 3 ns, enable 4 ns | | |
| 74HC574 | setup 12 ns, hold 5 ns | | |
| 74HC191 | clock to Q | 29 ns | 43 ns |
| 74HC191 | clock to `/RC` | 16 ns | 25 ns |
| 74HC191 | `/CE` to `/RC` | 18 ns | 25 ns |
| 74HC191 | load to Q | 27 ns | 44 ns |
| 74HC191 | setup: `/CE` 20 ns, data before the end of the load 20 ns. Data hold after the load: 5 ns | | |
| 74HC245 | A to B | 9 ns | 18 ns |
| 74HC245 | enable / disable | 11 / 15 ns | 30 / 30 ns |
| 74HC138 | address or enable to Y | 15-17 ns | 30 ns |
| 74HC157 | input or select to Y | 13-15 ns | 25 ns |
| 74HC257 | input to Y | 13 ns | 22 ns |
| 7400, 7402, 7408, 7432 | | 9 ns | 18 ns |
| 7421 | | 12 ns | 22 ns |
| 7430 | | 15 ns | 26 ns |
| AT27C1024-45 (microcode) | address to output | | 45 ns |
| AT28C256-15 (program) | address 150 ns, `/OE` 70 ns, turn-off 50 ns | | |
| AS6C1008-55 (RAM) | address 55 ns, `/OE` 30 ns, turn-off 20 ns | | |
| AS6C1008-55 (RAM) | write pulse 45 ns, data setup 25 ns, address and data hold after the write 0 ns | | |
| 74LS382 x 2 | operand to the 8-bit result and flags | 45 ns | 70 ns |

Where they come from: Nexperia datasheets for the 74HC parts (National's for the 74HC191, where Philips gives 26 / 48 ns for clock to Q), Microchip's (Atmel) AT27C1024, Atmel's AT28C256 and Alliance's AS6C1008 (March 2023).

Two of them are assumptions:

- The EPROM speed. The part I'm going for is the AT27C1024-45PU (45 ns, DIP-40, one-time programmable), and this uses its 45 ns for the typical column too. Every result below moves with it, one to one: a 150 ns chip, which is what most used ones are, adds 105 ns to the high half.
- The 74382. They aren't bought yet, and I couldn't open its datasheet, so the 45 / 70 ns for both chips with the carry between them is an estimate for the LS version.

## How Long Each Half Has to Be

### High Half

The longest thing that has to settle before the clock falls is the RAM's chip select for a write:

| Step | Typical | Maximum |
| ---- | :-----: | :-----: |
| Micro-PC, clock to Q (or the flags' 74173, same delay) | 20 ns | 37 ns |
| EPROM | 45 ns | 45 ns |
| 74245 enable of the new address driver | 11 ns | 30 ns |
| Address decoder: NAND, 7430, NAND | 33 ns | 62 ns |
| Total | 109 ns | 174 ns |

In short: the EPROM's access time plus 65 ns typical, 130 ns worst case.

### Low Half

| Path | Typical | Maximum |
| ---- | :-----: | :-----: |
| `SUB A, [XY]` to the flags: strobe gates (2 x 7400), RAM `/OE`, the two 74382, zero detect (7402 + 7421), flag mux (74157), 74173 setup | 139 ns | 213 ns |
| Fetch: strobe gates, EEPROM `/OE`, 74377 setup | 100 ns | 118 ns |
| 74191 loading from the RAM: strobe gates, RAM `/OE`, setup before the load ends | 68 ns | 86 ns |
| 16-bit count with a carry through all 4 chips: clock to `/RC`, two times `/CE` to `/RC`, `/CE` setup | 72 ns | 95 ns |
| RAM write pulse | 45 ns | 45 ns |

The ALU with a memory operand is the longest one, like `memory-strobes.md` already says.

### Whole Cycle

Some paths don't care about the clock's low level and get the whole period. The longest is an ALU operation with a register, like `ADD A, B`: micro-PC, EPROM, source decoder (74138), the register's output enable (74173), the two 74382, zero detect, flag mux and setup. That's 192 ns typical and 289 ns worst case, less than the two halves together, so it doesn't limit anything.

The fetch is the other one. Besides the `/OE` in the low half, the program ROM needs 150 ns from its address and its chip select. The address settles after the micro-PC, the EPROM and the address driver (up to 112 ns), the address decoder selects the ROM (62 ns), and then come the 150 ns and the IR's setup: 336 ns worst case, from the rising edge to the next one. That's the longest path over the whole cycle, but it still fits in the 387 ns period. With the ROMs' `/CE` tied to ground (see Floating Buses) the decoder drops out of it.

### Result

| | Typical | Worst case |
| - | :-----: | :--------: |
| Shortest high half | 109 ns | 174 ns |
| Shortest low half | 139 ns | 213 ns |
| Shortest period | 248 ns (4.0 MHz) | 387 ns (2.6 MHz) |
| Fastest clock with 50% duty | 3.6 MHz | 2.3 MHz |

The plan is to run the breadboard at 1 MHz. There it works with the high time anywhere between 0.17 and 0.79 µs, so there's about 2.5 times the margin, but the duty cycle matters. A 555 astable doesn't give 50%, so the high and the low time are both worth checking with the scope, not only the frequency.

Tying the program ROMs' `/OE` to ground (see Floating Buses below) takes the fetch out of the low half: it gets the whole cycle instead.

## Around the Rising Edge

On the rising edge everything that was gated to the low half ends, and at the same moment the registers start changing for the next step. Each of these is a small race between the gate that ends something and the path that changes its inputs.

### Loads

What ends the load is always one gate (the OR of a 74191's load or of `J_REG`'s clock), 8 ns typical and 18 ns worst case, plus 5 ns of hold. What changes the data is always slower:

- If a register or the IR drives the data bus, it only goes away through the micro-PC, the EPROM and an output disable, which takes well over 50 ns.
- If the RAM drives it, `nMEM_RD` ends two gates after the edge and then the RAM turns off.
- After that nothing drives the bus, and it just holds the last value on its own capacitance.

So the loads are fine. The registers that load on the edge itself (74173, 74377) need 1 to 4 ns of hold, and get the same slow paths.

### The End of a Write

`nMEM_WR` goes back up two gate delays after the rising edge (the clock inverter and the strobe gate of the 7400): 18 ns typical, 36 ns worst case. The RAM needs 0 ns of address hold after that. In most writes the address stays much longer, because it only changes through the EPROM.

The exception is a write with auto-increment (`ST XY+`, `ST MAR+`, and the pushes). There the address register counts on that same edge, and the address moves after the 74191's clock to Q plus its 74245: 38 ns typical. So the write ends about 20 ns before the address moves with typical chips, but nothing guarantees it, because the datasheets don't give minimum delays. If the address wins, the same byte also gets written into the next address.

- With `PUSH` and `CALL` it doesn't matter: the stray write lands one byte below, on free stack.
- With `ST XY+` and `ST MAR+` it would corrupt the next byte, so it's the one to look at with the scope: `nMEM_WR` against A0 on the RAM during an `ST XY+`.
- Into the MMIO it's a bit tighter, because the 7432 that clocks the 74377 adds a third gate (26 ns typical), and the register's enable needs 4 ns of hold after it.

The fix, if it's ever needed, is the "active-low control bits" idea from `memory-strobes.md`: with `OR(nMEM_WR, CLK)` the write ends one gate after the edge instead of two.

## The Loop in LD X, XY and LD Y, XY

X and Y are 74191s, and while they load they are transparent for the whole low half of the clock. In `LD X, XY` and `LD Y, XY` the pair is also the address being read. So the byte that arrives changes the address, the RAM answers with the byte at the new address, that one loads too, and it goes on until the clock rises.

This is not only a real-chip problem, Digital does it too. With `mem[0x10] = 0x20`, `mem[0x20] = 0x30` and `mem[0x30] = 0x30`, `LD Y, XY` at `0x0010` should give Y = `0x20`, and `CPU.dig` gives `0x30`.

There's no temporary register to route it through, so both are not instructions any more: the assembler rejects them, and the emulator stops if it runs into one. `LD X, XY+` and `LD Y, XY+` were already out for a similar reason. Loading X or Y through the MAR or the stack is fine, and so is loading A-F through XY.

No other instruction has a loop like this. The check was over every control word that loads X, Y, the MAR or the SP.

## Buses

### Two Drivers at Once

No control word of the microcode enables two drivers on the data bus, and the address bus always has exactly one driver per byte. That's all 88 different control words, checked against the output enables in the netlists.

Between two steps there is a short overlap when the driver changes (say from the PC to the MAR): both enables come from the EPROMs at almost the same time, and a 74245 turns on in 11 ns but turns off in 15 ns. For a few ns two outputs fight. It doesn't break anything, but it's a current spike on the supply in almost every cycle, so every chip needs its 100 nF capacitor, and the bus drivers first.

### Floating Buses

- Nothing drives the data bus in a lot of steps (every fetch, the INC/DEC steps and so on). A floating CMOS input sits somewhere in the middle and draws current, and many inputs hang on that bus. Eight pull-up resistors fix it. They should be 4.7k or more: the bus holding its last value for a moment after a driver turns off is what gives the loads their hold time (see Loads above), and a 10k resistor against the bus capacitance takes about a microsecond to move it, so it doesn't get in the way.
- The 16 lines from the program ROMs to the IR float whenever the ROM isn't being read. That bus only goes to the IR, so on the breadboard the ROMs' `/CE` and `/OE` can simply go to ground: the lines never float, and the fetch gets a whole cycle.

## Logic Levels

A 74HC input wants at least 3.15 V for a high at 4.5 V (3.5 V at 5 V). Three kinds of outputs in this CPU don't promise that:

- The 74382. I only found it as LS and F, not as HC. An LS output only guarantees 2.7 V. Its outputs go to the two 74257, the 7402 and the two 74157 that take the flags, so either those are 74HCT (which take TTL levels), or the ten 74382 outputs get pull-ups.
- The clock. A bipolar NE555 only reaches about 3.3 to 3.6 V, and 74LS gates in the clock module are no better. A CMOS 555, or a 74HCT gate or buffer as the last thing before the clock net, solves it.
- The EPROMs, the EEPROMs and the RAM only guarantee 2.4 V. With nothing but CMOS inputs to drive they usually go much higher, so this is one to measure, on a control bit and on a data line.

## Clock and Reset

- About 40 clock inputs hang on one net. On a breadboard that makes slow edges and different arrival times. A buffer (74HC244 or 74HC541) with one output per group of chips keeps the edges sharp.
- The clock source isn't picked yet, and 1 MHz is the target. A bipolar NE555 is near its limit there and doesn't reach a 74HC high level (see Logic Levels). A CMOS 555 like the TLC555 is rated up to 2 MHz. A 1 MHz crystal oscillator gives clean edges and close to 50% duty without any tuning, and the 555 could stay for the slow and the manual clock.
- Switching between the manual and the automatic clock can cut a pulse short, and a runt high pulse breaks the rule of the two halves for one step. Switch only while the CPU is halted or in reset.
- The reset is taken in by a single flip-flop stage, which is fine at these speeds, and everything it does happens in one clock edge, so a bouncing button can't leave it half done. What happens on each edge, from the press to the first fetch, is in `reset.md`.
- During reset the EPROMs are off and the pull resistors hold the control lines. They should be 10k or less, so the lines settle well inside half a cycle. If the reset comes in the middle of a step where the MAR, XY or the SP drives the address bus, that driver stays on against the reset buffer for a fraction of a microsecond, until its line is pulled back. It's harmless.
- In `RFILE.dig`, the 7404 that feeds the load decoder's `/GA` and `/GB` does the same as tying them to ground, because `G` already has `REG_LD_EN`.

## Things to Fix or Measure

| What | Why | How |
| ---- | --- | --- |
| Clock high and low time | Each half has a minimum (174 and 213 ns worst case) | Scope on `CLK`, at the speed it will run |
| End of a write with auto-increment | The address may move before the write ends | Scope `nMEM_WR` against A0 during `ST XY+`. If it's close, gate the strobes with one OR instead of two NANDs |
| High level of the 74382, the clock and the memories | 74HC inputs want 3.15 V or more | Measure. 74HCT where needed, or pull-ups |
| Data bus | Floats in most steps | 8 pull-ups, 4.7k to 10k |
| ROM to IR lines | Float when the ROM isn't read | ROMs' `/CE` and `/OE` to ground |
| Clock net | About 40 inputs | Buffer with one output per group |
| Clock select | Runt pulse when switching | Switch only while halted or in reset |
| Supply | Current spikes when the bus driver changes | 100 nF at every chip |
| EPROM speed grade | Sets the high half | The numbers here are for the AT27C1024-45. A slower one adds the difference to the high half |

## What Changes on the FPGA

The VHDL port doesn't have most of this, but three things here can't be copied as they are:

- The transparent loads. An FPGA register loads on an edge, so X, Y, the MAR and the SP become normal registers that load on the rising edge. Then `LD X, XY` would work there, like in the emulator before, but not in Digital or on the breadboard, so it stays out.
- The gated clocks. `J_REG` and the MMIO registers get the plain clock and an enable instead.
- The strobes. Block RAM is clocked, so it can't answer in the same step from a level. Clocking the RAM on the falling edge keeps the two halves as they are here: the address settles in the high half and the data is there for the low half.

Also, tri-state buses don't exist inside an FPGA, so each bus becomes a multiplexer. The hold races and the logic levels go away, and the tools report the longest path themselves. It should run at tens of MHz there, so comparing it with the 1 MHz breadboard shows how much of the speed limit is the chips and the wiring, and not the design.

## For the Planned I/O

- PS/2: the keyboard sends the next byte whenever it wants, and a key release is two or three bytes in a row, about a millisecond each. If the program is busy for longer, a byte is lost. Holding the PS/2 clock low (open collector) while the ready bit is set makes the keyboard wait and keep the bytes in its own buffer.
- Timer: the 74HC590 runs on its own oscillator, so a read can catch it in the middle of a count and get a mix of the old and the new value. Reading it twice until both values match solves it in software.
