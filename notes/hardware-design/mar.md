# Memory Address Register (MAR)

## Overview & Memory Layout

The Memory Address Register (MAR) is a 16-bit synchronous up/down counter with parallel load and tri-state outputs. It acts as the bridge between the internal data bus and the external address bus.

It's used for memory reads and writes (`LD REG, MAR`, `ST MAR, REG`), for the indirect jumps and calls (`JMP MAR`, `CALL MAR`), and by `RET`, which pops the return address into it. The direct jumps and calls don't use it, they go through the jump register (see `jump_register.md`).

The MAR is programmer-visible, since programs load it, count it and use it directly, but unlike the XY register pair it's not part of the register file: it can't be a source or a destination of `MOV R1, R2`, and it can't be read back directly, because it only outputs to the address bus (the only way is through the SP, with `MOV SP, MAR`). The one thing that happens automatically is that `RET` and `RETcc` overwrite it, so whatever was in the MAR is lost after them (after `RETcc` only when it returns).

The MAR is split into two parts, the lower byte: MARL and the higher byte: MARH

It can be loaded one byte at a time from the data bus, incremented, decremented, or driven into the address bus.

## Hardware Architecture & Data Path

The MAR is built using x4 4-bit up/down counters, chained together to behave as a 16-bit counter. Parallel load inputs allow bytes to be written into MARL or MARH, which is decoded as sub-opcodes of the instruction.

The tri-state buffers connect the MAR to the address bus.

<img src="../Attachments/mar_dig.png" alt="MAR" width="800" />

## Control Signals & Operation Logic

| Signal     | Active Level | Function                                               |
| ---------- | ------------ | ------------------------------------------------------ |
| `nMARL_LD` | LOW          | Enables parallel load into MARL                        |
| `nMARH_LD` | LOW          | Enables parallel load into MARH                        |
| `nMAR_OE`  | LOW          | Drives the MAR onto the Address bus                    |
| `nMAR_INC` | LOW          | Enables counting on the 74191s                         |
| `MAR_DIR`  | HIGH         | Sets counter direction (LOW for `INC`, HIGH for `DEC`) |
### Operations

| Operation                 | Signals triggered     |
| ------------------------- | --------------------- |
| MOV MARL, Imm/REG         | `nMARL_LD`            |
| MOV MARH, Imm/REG         | `nMARH_LD`            |
| LD REG, MAR / ST MAR, REG | `nMAR_OE`             |
| LD REG, MAR+ / ST MAR+, REG | `nMAR_OE`, `nMAR_INC` |
| JMP MAR / CALL MAR (last step) | `nMAR_OE` (+ `nPC_LD`) |
| MOV SP, MAR               | `nMAR_OE` (+ `nSP_LD`) |
| MOV MAR, SP               | `nMARL_LD`, then `nMARH_LD` (from `nSPL_OE`, `nSPH_OE`) |
| RET / RETcc               | `nMARL_LD`, then `nMARH_LD` (popped from the stack), then `nMAR_OE` (+ `nPC_LD`) |
| INC MAR                   | `nMAR_INC`            |
| DEC MAR                   | `nMAR_INC`, `MAR_DIR` |
## Timing, Latches & Critical Paths

When counting, the MAR is synchronous and edge-triggered: its outputs change only on the rising clock edge, after the counter propagation delay `t_pd`. This is the same principle as the Stack Pointer.

The load is different, because the 74191's load is asynchronous. `nMARL_LD` and `nMARH_LD` are each ORed with the clock (the 2 OR gates), so a byte only loads while the clock is low, in the second half of the cycle. During that half the MAR follows the data bus, and it keeps whatever was there when the clock goes back high. More about this in `design-decisions/74191-loadsync.md`.

## Design Justifications

### Dedicated Up/Down Counter Instead of a Plain Register

A plain register would only enable me to save data and output address. Without an incrementing/decrementing MAR, copying a block of RAM from one buffer to another would require constantly updating MAR byte-by-byte using register transfers.
In order to avoid using more tri-state buffers and wire the MAR output to the data bus, making the ALU compute the INC/DEC, I decided to make the MAR itself an up/down counter, which saves cycles and keeps the ALU free for arithmetic.

### MAR vs XY

XY are up/down counters in the register file, so they can be read and written like any other register, and they can also drive the address bus. The MAR is only loaded from the data bus and only drives the address bus, so it's dedicated to memory access. Keeping them separate means the CPU has two pointers at once: for example, XY can point to the source of a block copy while the MAR points to the destination.

## Physical TTL Mapping

| Part                             | Chip  | Quantity |
| -------------------------------- | ----- | -------- |
| Counter (16 bits)                | 74191 | 4        |
| Buffers to the address bus       | 74245 | 2        |
| Load gating (`nMARL_LD`, `nMARH_LD` OR CLK) | 2 OR (7432) | shared |

The 2 OR gates are generic gates in `MAR.dig` for now (see `planning/issues.md`). On the breadboard they'll be 2 gates of a 7432 shared with other modules.
