# Status Register

## Overview & Memory Layout

The Status Register (SR) is a 4-bit register that stores the ALU condition flags: Zero (Z), Carry (C), Negative (N), and Overflow (V).

The register is not programmer-visible as a general-purpose register. It is used implicitly by the CPU for conditional jumps, and it can be saved and restored through the stack with `PUSHF` and `POPF`.

When it's pushed, the flags take the lower 4 bits of the byte, and the upper 4 bits are always 0. The order is `0000VCNZ`: bit 0 is Z, bit 1 is N, bit 2 is C and bit 3 is V. It's not the same order as in the Control Unit's address (Z, C, N, V in bits 12-15), because C and N are swapped so that each 74173 holds two neighbouring bits (see below).

It used to also have the Interrupt flag (I) and the B flag, but they were removed together with the interrupts (see `design-decisions/interrupts.md`).

## Hardware Architecture & Data Path

The Status Register has two input sources, selected by a 74157 2-to-1 multiplexer:

- ALU: supplies the condition flags during normal execution.
- Data Bus: supplies the saved flags during a `POPF`.

After the MUX, the flags are stored in two 74173 4-bit registers, using only two bits of each: one holds Z and N, the other one C and V. That way each pair has its own load signal, so an instruction can load Z and N without touching C and V.

The reset pins of the 74173s are grounded, so the flags have no reset and power up with random values. The module's `nRST` pin isn't connected to anything inside.

The register outputs feed directly into the Control Unit, so the flags can be evaluated for conditional jumps. The same outputs are also connected to a 74245 (tri-state buffer) that drives the data bus, which is how the flags get pushed onto the stack. Its 4 unused inputs are tied to ground, so the upper half of the pushed byte is always 0.

<img src="../Attachments/sr_dig.png" alt="Status Register" width="650" />

## Control Signals & Operations

| Signal   | Active Level | Function                                   |
| -------- | ------------ | ------------------------------------------ |
| `FL_SEL` | High         | Selects the input between ALU and data bus |
| `nFL_OE` | Low          | Outputs the flags onto the data bus        |
| `nFLZN_LD` | Low         | Loads the Z and N flags                    |
| `nFLCV_LD` | Low         | Loads the C and V flags                    |

### Operations

| Operation        | Main Signals Triggered |
| ---------------- | ---------------------- |
| Arithmetic instructions and `CP` (`ADD`, `ADC`, `SUB`, `SBC`, `INC A`, `DEC A`) | `nFLZN_LD`, `nFLCV_LD` |
| Logic instructions (`AND`, `OR`, `XOR`) | `nFLZN_LD` |
| Shifts (`SHR A`, `ROR A`) | `nFLCV_LD` |
| `PUSHF`          | `nFL_OE`               |
| `POPF`           | `nFLZN_LD`, `nFLCV_LD`, `FL_SEL` |

## Timing, Latches & Critical Paths

The register is synchronous. Its outputs change only on the rising clock edge, after the setup time and propagation delay.
