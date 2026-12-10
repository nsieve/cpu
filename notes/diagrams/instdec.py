# Where the bits of the instruction go, for notes/opcodes&microinstructions/instructiondecoding.md.
# The IR (digital/IR.dig), the register file's decoders and the SRC_SEL mux (digital/RFILE.dig).

from draw import Diagram

d = Diagram(900, 560)

# the program ROM fills both halves of the IR
d.box(250, 30, 300, 50, "Program ROM")
d.bus((400, 80), (400, 110), (310, 110), (310, 150))
d.bus((400, 110), (490, 110), (490, 150))
d.text(410, 96, "16 bits", size=11, anchor="start")

d.box(240, 150, 140, 60, "IR High Byte", "[15:8]", size=13)
d.box(420, 150, 140, 60, "IR Low Byte", "[7:0]", size=13)

# the whole high byte is the opcode the control unit sees
d.box(30, 150, 140, 60, "Control Unit", "(+ step, flags)", size=13)
d.bus((240, 180), (170, 180))
d.text(205, 165, "Opcode", size=11)

# the low byte: to the data bus or to the low byte of the address bus
d.bus((560, 180), (600, 180), (600, 145), (640, 145))
d.bus((600, 180), (600, 215), (640, 215))
d.box(640, 120, 110, 50, "Buffer")
d.signal(695, 120, "top", "nIRD_OE", size=11)
d.box(640, 190, 110, 50, "Buffer")
d.signal(695, 240, "bottom", "nIRA_OE", size=11)
d.bus((750, 145), (790, 145))
d.text(797, 145, "Data Bus", size=12, anchor="start")
d.bus((750, 215), (790, 215))
d.text(797, 209, "Address Bus", size=12, anchor="start")
d.text(797, 224, "(low byte)", size=11, anchor="start")

# [10:8] goes down to the load decoder, and to the SRC_SEL mux
d.wire((310, 210), (310, 330))
d.text(316, 240, "[10:8]", size=11, anchor="start")
d.wire((310, 270), (460, 270), (460, 300))
# [7:5] goes to the other input of the mux
d.wire((490, 210), (490, 250), (520, 250), (520, 300))
d.text(496, 232, "[7:5]", size=11, anchor="start")

d.trapezoid([(420, 300), (560, 300), (535, 350), (445, 350)], "Source Mux", size=12, cy=332)
d.text(460, 311, "1", size=10)
d.text(520, 311, "0", size=10)
d.signal(548, 325, "right", "SRC_SEL", length=40, size=11)

d.box(240, 330, 140, 50, "Load Decoder")
d.signal(240, 355, "left", "REG_LD", length=40, size=11)
d.wire((490, 350), (490, 380))
d.box(420, 380, 140, 50, "Output Decoder")
d.signal(560, 405, "right", "REG_OE", length=40, size=11)

# the decoders pick one register each
d.box(240, 480, 320, 50, "Register File", "A, B, C, D, E, F, X, Y", size=13)
d.wire((310, 380), (310, 480))
d.text(316, 440, "load", size=11, anchor="start")
d.wire((490, 430), (490, 480))
d.text(496, 455, "output", size=11, anchor="start")

d.save("instdec_block.svg")
