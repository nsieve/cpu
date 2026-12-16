# Block diagram of the register file (digital/RFILE.dig), for notes/hardware-design/regfile.md.
# On top, the two decoders and the source mux, which pick the register. Below, the registers
# and the buffers that put them on the data bus and the address bus.
# What it shows is checked by digital/tests/RFILE_tests.txt.

from draw import Diagram

d = Diagram(900, 760)

# ---- picking the register ----------------------------------------------------

LD = 300            # the middle of the load decoder
OE = 520            # the middle of the source mux and the output decoder

d.text(LD, 30, "IR [10:8] (Rdst)", size=12)
d.text(570, 30, "IR [7:5] (Rsrc)", size=12)

d.wire((LD, 42), (LD, 185))
d.wire((LD, 70), (480, 70), (480, 110))
d.wire((570, 42), (570, 110))

d.trapezoid([(OE - 80, 110), (OE + 80, 110), (OE + 55, 155), (OE - 55, 155)], "Source Mux", size=12, cy=138)
d.text(480, 121, "1", size=10)
d.text(560, 121, "0", size=10)
d.signal(OE + 68, 132, "right", "SRC_SEL", length=40, size=11)

d.box(LD - 75, 185, 150, 50, "Load Decoder")
d.signal(LD - 75, 210, "left", "REG_LD", length=40, size=11)
d.wire((OE, 155), (OE, 185))
d.box(OE - 75, 185, 150, 50, "Output Decoder")
d.signal(OE + 75, 210, "right", "REG_OE", length=40, size=11)

d.wire((LD, 235), (LD, 260))
d.text(LD, 274, "A_LD (to the ALU)", size=11)
d.text(LD, 289, "B_LD-F_LD, X_LD, Y_LD", size=11)
d.wire((OE, 235), (OE, 260))
d.text(OE, 274, "A_OE (to the ALU)", size=11)
d.text(OE, 289, "B_OE-F_OE, X_OE, Y_OE", size=11)

# ---- the registers -----------------------------------------------------------

d.bus_bar(60, 320, 28, 420, "8-bit Data Bus")

# B-F: the 74173s have their own tri-state outputs, so they go straight to the bus
d.box(300, 340, 220, 80, "B, C, D, E, F")
d.bus((88, 360), (300, 360))
d.bus((300, 400), (88, 400))
d.signal(520, 355, "right", "Load: B_LD-F_LD", size=11)
d.signal(520, 380, "right", "Output: B_OE-F_OE", size=11)
d.signal(520, 405, "right", "Clear: RST", size=11)

# X: high byte of the XY counter
d.box(300, 490, 220, 70, "X", "(high byte of XY)", size=13)
d.bus((88, 470), (340, 470), (340, 490))
d.signal(420, 490, "top", "X_LD OR CLK", size=11)
d.signal(490, 490, "top", "XY_DIR", size=11)
d.box(140, 518, 90, 34, "Buffer", size=12)
d.signal(185, 518, "top", "X_OE", length=20, size=11)
d.bus((300, 535), (230, 535))
d.bus((140, 535), (88, 535))

# Y: low byte, its carry counts X
d.box(300, 630, 220, 70, "Y", "(low byte of XY)", size=13)
d.bus((88, 610), (340, 610), (340, 630))
d.signal(420, 630, "top", "XY_DIR", size=11)
d.wire((480, 630), (480, 560))
d.text(486, 595, "carry", size=11, anchor="start")
d.signal(380, 700, "bottom", "Y_LD OR CLK", size=11)
d.signal(475, 700, "bottom", "nXY_INC", size=11)
d.box(140, 658, 90, 34, "Buffer", size=12)
d.signal(185, 658, "top", "Y_OE", length=20, size=11)
d.bus((300, 675), (230, 675))
d.bus((140, 675), (88, 675))

# both bytes to the address bus through one pair of buffers
d.bus((520, 525), (600, 525), (600, 585), (640, 585))
d.bus((520, 665), (600, 665), (600, 615), (640, 615))
d.text(608, 545, "A15-A8", size=11, anchor="start")
d.text(608, 645, "A7-A0", size=11, anchor="start")
d.box(640, 570, 110, 60, "Buffers", size=13)
d.signal(695, 570, "top", "nXYA_OE", size=11)
d.bus((750, 600), (790, 600))
d.text(797, 594, "Address Bus", size=12, anchor="start")
d.text(797, 609, "(16 bits)", size=11, anchor="start")

d.save("regfile_block.svg")
