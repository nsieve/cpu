# Stack Pointer

## Overview & Memory Layout

The Stack Pointer, or _SP_, is a 16-bit register that points to the Stack, which is a section of the RAM, in which temporary data is stored.
The SP is divided into two registers, named SPL (the low byte of the SP) and SPH (the high byte of the SP).

The Stack Pointer follows an Empty Stack convention with downward growth, meaning the SP points to the next available unallocated memory address rather than the last pushed element.
### Initialization

At the start of the program, the Stack Pointer is loaded via software. The hardware doesn't fix where the stack goes, but my programs put it at `0xBAFF`, right below the framebuffer area (see `memory_map.md`).

## Hardware Architecture & Data Path

The SP uses 4 up/down counters in order to be able to access the entire address of memory. For its outputs, and in order to connect to both the address and data bus, tri-state ICs were utilized.

<img src="../Attachments/sp_block.svg" alt="Stack Pointer Block Diagram" width="700" />

<img src="../Attachments/sp_dig.png" alt="Stack Pointer" width="1000" />

As seen in the diagram, x4 74191 (4-bit Synchronous Up/Down Binary Counters) and x4 74245 (8-bit Tri-State Buffers) are used. The 74191 is the actual Stack Pointer, while the buffers are used to choose between not outputting the SP, outputting it to the address bus (2 of them, with `nSP_OE`), or outputting either SPL or SPH to the data bus (one each, with `nSPL_OE` and `nSPH_OE`).

The four 74191s are chained like the MAR and XY: `nSP_INC` goes to `/CE` of the first one, and each chip's `/RC` goes to `/CE` of the next one, so a chip only counts when all the ones below it are at their end. They load from the address bus, not the data bus, which is how `MOV SP, MAR` and `MOV SP, XY` work. The SP has no reset, so the program has to load it before using the stack.

| Pin       | Bits | Direction | Active | Function                                                 |
| --------- | ---- | --------- | ------ | -------------------------------------------------------- |
| `A_IN`    | 16   | in        | -      | the address bus, what the SP loads                       |
| `A_OUT`   | 16   | tri-state | -      | to the address bus: the SP                               |
| `D_OUT`   | 8    | tri-state | -      | to the data bus: SPL or SPH                              |
| `nSP_INC` | 1    | in        | low    | count on the clock edge                                  |
| `SP_DIR`  | 1    | in        | high   | the direction: 0 = up (`POP`), 1 = down (`PUSH`)         |
| `nSP_LD`  | 1    | in        | low    | load `A_IN` while the clock is low                       |
| `nSP_OE`  | 1    | in        | low    | put the SP on the address bus                            |
| `nSPL_OE` | 1    | in        | low    | put SPL on the data bus                                  |
| `nSPH_OE` | 1    | in        | low    | put SPH on the data bus                                  |
| `CLK`     | 1    | in        | -      | the CPU clock                                            |

## Control Signals & Operation Logic

| Signal    | Active Level | Function                                                |
| --------- | ------------ | ------------------------------------------------------- |
| `nSP_INC` | LOW          | Enables counting on the 74191s                          |
| `SP_DIR`  | HIGH         | Sets counter direction (HIGH for `PUSH`, LOW for `POP`) |
| `nSP_LD`  | LOW          | Enables parallel data loading on the 74191s             |
| `nSP_OE`  | LOW          | Drives 16-bit SP address onto the Address Bus           |
| `nSPL_OE` | LOW          | Drives SPL onto the Data bus                            |
| `nSPH_OE` | LOW          | Drives SPH onto the Data bus                            |
## Timing, Latches & Critical Paths

When counting, the 74191 is a fully synchronous edge-triggered counter, and its outputs transition ONLY on the rising edge of the clock input.

The load is different, because the 74191's load is asynchronous. `nSP_LD` (`MOV SP, MAR` and `MOV SP, XY`, which load the SP from the address bus) is ORed with the clock, so the SP only loads while the clock is low, in the second half of the step, and keeps whatever was on the address bus when the clock goes back high. More about this in `design-decisions/74191-loadsync.md`.

Now, the difference in execution cycles between `PUSH` and `POP` operations can be explained this way. (These are the steps after the fetch: `isa.md` counts the fetch too, so there `PUSH` takes 2 cycles and `POP` 3.)
### PUSH (1 Step)

The Stack Pointer points to the top of the stack (`0xBAFF`) and, on a single cycle, the RAM stores the current information from a register that is on the data bus on the current address the SP is pointing to, which is then decremented.

During execution of step 1, SP drives a completely stable address onto the bus. 
On the rising clock edge, the RAM latches the incoming register data simultaneously as SP decrements. Because SP does not change states until AFTER the clock edge triggers, no race condition or address instability occurs.
This happens because of the physical propagation delay (t_pd) of the 74HC191. Static RAM architectures have an address hold time requirement (t_h) of 0 ns relative to the active write edge. Because the 74HC191 has a propagation delay between 31 ns and 38 ns (at Vcc = 4.5V), the address remains driven on the bus well after the memory write cycle completes, completing safely the operation.
This only works because `MEM_WR` is gated with the clock, so the write ends right at the rising edge. Without the gating, the write would last until the EPROM outputs change, an access time after the edge, when the SP has already changed (see `design-decisions/memory-strobes.md`).

<img src="../Attachments/sp_vw.png" alt="Stack Pointer" width="400" />

### POP (2 Steps)

The Stack Pointer is first pointing to the next address to be pushed, so the first thing that must be done is increment the SP, and on the next cycle, the RAM is read and copied to a register. That means the stack is LIFO (Last-in-First-Out).

Attempting to do a single-cycle `POP` is not possible, because the SP is pointing at an empty memory slot, so to solve this, the instruction is done in two steps.
First, the pointer is adjusted by doing an increment, and on the second cycle, the RAM can read the value because it is now pointing at the last pushed data.
It is for the exact same reason that the `PUSH` is able to be performed in one cycle that the `POP` is not.
## Verification

- `digital/tests/SP_tests.txt`: loading from the address bus and the three outputs, a push and a pop (counting down and up), and counting 600 times down and then up, with the carry going through all four 74191s.
- `digital/tests/check_cpu.py`: every program runs in `CPU.dig` and in the emulator at the same time, and the address and data buses are compared in every cycle, so every push and pop is checked, and the RAM (with the stack in it) is compared at the end.

More about the tests in `verification.md`.

## Design Justifications

### Dedicated Counters Instead of ALU Routing

Using dedicated 74191 counters allow for `PUSH` and `POP` to modify addresses automatically without passing SP through the main ALU, keeping the ALU free for arithmetic and saving clock cycles.

### 16-bit SP Instead of 8-bit SP

Having a full 16-bit SP allows the stack to reside anywhere in the 64KB address space rather than locking it in one place and having only 256 memory bytes of capacity.

### Downward Growth

Although modern CPUs work with upward growth, my intention was to match standard hardware conventions, and also because the lower addresses of RAM already contain the zero page.

## Physical TTL Mapping

| Part                                   | Chip          | Quantity |
| -------------------------------------- | ------------- | -------- |
| Counter (16 bits)                      | 74191         | 4        |
| Buffers (2 to the address bus, SPL and SPH to the data bus) | 74245 | 4 |
| Load gating (`nSP_LD` OR CLK)          | 1 OR (7432)   | shared   |

That's 8 chips. The OR gate is a generic gate in `SP.dig` for now (see `planning/issues.md`). On the breadboard it'll be a gate of a 7432 shared with other modules.
