# Block diagram of the MAR (digital/MAR.dig), for notes/hardware-design/mar.md.
# Each byte loads from the data bus on its own, and the two count together as one 16-bit
# counter. What it shows is checked by digital/tests/MAR_tests.txt.

from draw import Diagram

d = Diagram(820, 410)

d.bus_bar(60, 40, 28, 330, "8-bit Data Bus")

d.box(260, 120, 160, 60, "MARH", "(high byte)", size=13)
d.bus((88, 100), (300, 100), (300, 120))
d.signal(345, 120, "top", "nMARH_LD OR CLK", size=11)

d.box(260, 260, 160, 60, "MARL", "(low byte)", size=13)
d.bus((88, 240), (300, 240), (300, 260))
d.signal(345, 260, "top", "nMARL_LD OR CLK", size=11)
d.wire((400, 260), (400, 180))
d.text(406, 222, "carry", size=11, anchor="start")
d.signal(310, 320, "bottom", "nMAR_INC", size=11)
d.signal(380, 320, "bottom", "MAR_DIR", size=11)

d.bus((420, 150), (480, 150), (480, 205), (520, 205))
d.bus((420, 290), (480, 290), (480, 235), (520, 235))
d.text(488, 168, "A15-A8", size=11, anchor="start")
d.text(488, 272, "A7-A0", size=11, anchor="start")
d.box(520, 190, 110, 60, "Buffers", size=13)
d.signal(575, 190, "top", "nMAR_OE", size=11)
d.bus((630, 220), (670, 220))
d.text(677, 214, "Address Bus", size=12, anchor="start")
d.text(677, 229, "(16 bits)", size=11, anchor="start")

d.save("mar_block.svg")
