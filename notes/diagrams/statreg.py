# Block diagram of the status register (digital/STATUS_REG.dig), for notes/hardware-design/statreg.md.
# The flag mux picks the ALU or the data bus, and Z/N and C/V have their own loads.
# What it shows is checked by digital/tests/STATUS_REG_tests.txt.

from draw import Diagram

d = Diagram(820, 450)

d.bus_bar(60, 40, 28, 380, "8-bit Data Bus")

d.text(400, 26, "Z, C, N, V from the ALU", size=12)
d.trapezoid([(250, 110), (450, 110), (420, 160), (280, 160)], "Flag Mux", size=12, cy=140)
d.text(300, 121, "1", size=10)
d.text(400, 121, "0", size=10)
d.bus((88, 80), (300, 80), (300, 110))
d.text(160, 70, "D3-D0 (POPF)", size=11)
d.bus((400, 38), (400, 110))
d.signal(265, 135, "left", "FL_SEL", length=40, size=11)

d.bus((350, 160), (350, 190), (270, 190), (270, 220))
d.bus((350, 190), (450, 190), (450, 220))
d.box(200, 220, 140, 55, "Z, N")
d.signal(200, 247, "left", "nFLZN_LD", length=40, size=11)
d.box(380, 220, 140, 55, "C, V")
d.signal(520, 247, "right", "nFLCV_LD", length=40, size=11)

d.bus((270, 275), (270, 320), (620, 320))
d.bus((450, 275), (450, 320), head=False)
d.text(627, 314, "Z, C, N, V", size=12, anchor="start")
d.text(627, 329, "(to the Control Unit)", size=11, anchor="start")

d.bus((360, 320), (360, 380), (240, 380))
d.box(120, 355, 120, 50, "Buffer")
d.signal(180, 405, "bottom", "nFL_OE", size=11)
d.text(300, 395, "0000VCNZ", size=11)
d.bus((120, 380), (88, 380))

d.save("statreg_block.svg")
