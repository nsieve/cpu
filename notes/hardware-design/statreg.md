# Status Register

## Overview & Memory Layout

The Status Register (SR) is a 4-bit register that stores the ALU condition flags: Zero (Z), Carry (C), Negative (N), and Overflow (V).

The register is not programmer-visible as a general-purpose register. It is used implicitly by the CPU for conditional jumps, and it can be saved and restored through the stack with `PUSHF` and `POPF`.

When it's pushed, the flags take the lower 4 bits of the byte, and the upper 4 bits are always 0. The order is `0000VCNZ`: bit 0 is Z, bit 1 is N, bit 2 is C and bit 3 is V. It's not the same order as in the Control Unit's address (Z, C, N, V in bits 12-15), because C and N are swapped so that each 74173 holds two neighbouring bits (see below).

It used to also have the Interrupt flag (I) and the B flag, but they were removed together with the interrupts (see `design-decisions/interrupts.md`).

<img src="../Attachments/statreg_block.svg" alt="Status Register Block Diagram" width="700" />

## Hardware Architecture & Data Path

The Status Register has two input sources, selected by a 74157 2-to-1 multiplexer:

- ALU: supplies the condition flags during normal execution.
- Data Bus: supplies the saved flags during a `POPF`.

After the MUX, the flags are stored in two 74173 4-bit registers, using only two bits of each: one holds Z and N, the other one C and V. That way each pair has its own load signal, so an instruction can load Z and N without touching C and V.

The reset pins of the 74173s are grounded, so the flags have no reset and power up with random values. The module's `nRST` pin isn't connected to anything inside.

The register outputs feed directly into the Control Unit, so the flags can be evaluated for conditional jumps. The same outputs are also connected to a 74245 (tri-state buffer) that drives the data bus, which is how the flags get pushed onto the stack. Its 4 unused inputs are tied to ground, so the upper half of the pushed byte is always 0.

| Pin        | Bits   | Direction | Active | Function                                                   |
| ---------- | ------ | --------- | ------ | ---------------------------------------------------------- |
| `Z_FLAG`, `C_FLAG`, `N_FLAG`, `V_FLAG` | 1 each | in | high | the flags from the ALU                     |
| `D_IN`     | 8      | in        | -      | the data bus (only the low 4 bits are used, for `POPF`)    |
| `D_OUT`    | 8      | tri-state | -      | to the data bus: `0000VCNZ` (`PUSHF`)                      |
| `Z`, `C`, `N`, `V` | 1 each | out | high | the stored flags, to the Control Unit                     |
| `FL_SEL`   | 1      | in        | high   | the input: 0 = the ALU, 1 = the data bus                   |
| `nFLZN_LD` | 1      | in        | low    | load Z and N on the clock edge                             |
| `nFLCV_LD` | 1      | in        | low    | load C and V on the clock edge                             |
| `nFL_OE`   | 1      | in        | low    | put the flags on the data bus                              |
| `CLK`      | 1      | in        | -      | the CPU clock                                              |
| `nRST`     | 1      | in        | low    | not connected inside (the flags have no reset)             |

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

The flags go straight into the address of the EPROMs, so the new flags reach the Control Unit right after the edge that loads them, like any other register. An instruction that sets the flags and the conditional jump right after it are never in the same step, so the jump always sees the new flags.

The path into the flags is the longest one in the CPU: in `SUB A, [XY]` the byte comes from the RAM in the second half of the step, goes through the ALU, the zero detect and the 74157, and has to be at the 74173s before the clock rises (more in `timing.md`).

## Verification

- `digital/tests/STATUS_REG_tests.txt`: loading from the ALU, loading from the data bus (only the low 4 bits), loading only Z and N (C and V keep their value) and only C and V, and keeping the flags without a load, with the data bus output turning off.
- `digital/tests/check_cpu.py`: every program runs in `CPU.dig` and in the emulator at the same time, and the flags are compared in every cycle.

More about the tests in `verification.md`.

## Physical TTL Mapping

| Part                          | Chip  | Quantity |
| ----------------------------- | ----- | -------- |
| Input mux (ALU or data bus)   | 74157 | 1        |
| Flags (Z and N, C and V)      | 74173 | 2        |
| Buffer to the data bus        | 74245 | 1        |

That's 4 chips.
