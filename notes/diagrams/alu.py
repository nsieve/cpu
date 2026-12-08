# Block diagram of the ALU module (digital/ALU.dig), for notes/hardware-design/alu.md.
# The ALU has its usual shape (both inputs on top, the output at the bottom).
# Every block's output comes out of its middle, and the inputs of a block come in at the
# same height. What it shows is checked by digital/tests/ALU_tests.txt.

from draw import Diagram

d = Diagram(800, 760)

CX = 380            # the middle of the mux, the accumulator and the ALU's A input
TOP = 90            # the height where both inputs of the mux come in

d.bus_bar(60, 60, 28, 540, "8-bit Data Bus")

# input mux: the data bus (0) or the ALU result (1), picked by A_SEL
d.trapezoid([(CX - 90, 120), (CX + 90, 120), (CX + 60, 180), (CX - 60, 180)], "Input Mux", cy=156)
d.text(CX - 50, 132, "0", size=11)
d.text(CX + 50, 132, "1", size=11)
d.signal(CX - 75, 150, "left", "A_SEL", length=50)
d.bus((88, TOP), (CX - 50, TOP), (CX - 50, 120))

# accumulator
d.box(CX - 90, 210, 180, 60, "Accumulator (A)")
d.bus((CX, 180), (CX, 210))
d.signal(CX - 90, 225, "left", "Load: A_LD or nA_LD", length=50)
d.signal(CX - 90, 255, "left", "Clear: RST", length=50)

# the two buffers, right next to the data bus, fed from A on its way down to the ALU
d.box(120, 320, 120, 50, "Buffer")
d.signal(180, 320, "top", "A_OE")
d.bus((CX, 345), (240, 345))
d.bus((120, 345), (88, 345))

d.box(120, 430, 120, 60, "Shift Right", "Buffer", size=13)
d.signal(180, 430, "top", "nSHR_OE")
d.signal(180, 490, "bottom", "SHR_IN0 (bit 7)")
d.bus((CX, 460), (240, 460))
d.bus((120, 460), (88, 460))

# ALU: B from the data bus on the left input, A from the accumulator on the right one
b_in, a_in, out = d.alu(CX - 160, 590, 200, 90, "ALU")
d.text(b_in, 603, "B", size=11)
d.text(a_in, 603, "A", size=11)
d.bus((CX, 270), (CX, 590))
d.bus((88, 560), (b_in, 560), (b_in, 590))
d.signal(CX - 160 + 35 * 40 / 90, 625, "left", "ALU_S0-S2", length=45)
d.signal(CX - 160 + 65 * 40 / 90, 655, "left", "ALU_CIN", length=58)

# result: out of the middle of the ALU, back to the input mux and to Zero Detect
LOOP = 500
RES = 705
d.text(LOOP - 55, RES - 13, "Result", size=12)
d.bus((out, 680), (out, RES), (580, RES))
d.bus((LOOP, RES), (LOOP, TOP), (CX + 50, TOP), (CX + 50, 120))
d.box(580, RES - 25, 120, 50, "Zero Detect")
d.wire((700, RES), (750, RES))
d.text(758, RES, "Z", anchor="start")
d.wire((530, RES - 6), (530, 655), (750, 655))
d.text(758, 655, "N", anchor="start")
d.text(536, 645, "bit 7", size=11, anchor="start")

# C and V: from the side of the ALU (crossing the result loop), or A[0] and 0 while the
# shifter is on
FM = [(600, 540), (670, 560), (670, 620), (600, 640)]
d.trapezoid(FM, "Flag", "Mux", size=12, cx=635, cy=590)
edge = 420 - 20 * 40 / 90                     # the ALU's right side, 20 below its top
d.wire((edge, 610), (600, 610))
d.text(510, 598, "Carry, Overflow", size=11, anchor="start")
d.wire((520, 560), (600, 560))
d.text(525, 548, "A[0], 0", size=11, anchor="start")
d.signal(635, 550, "top", "nSHR_OE", length=25)
d.wire((670, 575), (750, 575))
d.text(758, 575, "C", anchor="start")
d.wire((670, 605), (750, 605))
d.text(758, 605, "V", anchor="start")

d.text(735, 495, "Flags, to the", size=11)
d.text(735, 509, "Status Register", size=11)

d.save("alu_block.svg")
