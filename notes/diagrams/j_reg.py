# Block diagram of the jump register (digital/J_REG.dig), for notes/hardware-design/jump_register.md.
# What it shows is checked by digital/tests/J_REG_tests.txt.

from draw import Diagram

d = Diagram(680, 230)

d.bus_bar(60, 30, 28, 170, "8-bit Data Bus")
d.bus((88, 115), (260, 115))
d.box(260, 85, 170, 60, "Jump Register", "(74574)", size=13)
d.signal(345, 85, "top", "Clock: nJ_LD OR CLK", size=11)
d.signal(345, 145, "bottom", "Output: nJ_OE", size=11)
d.bus((430, 115), (500, 115))
d.text(507, 109, "Address Bus", size=12, anchor="start")
d.text(507, 124, "(high byte, A15-A8)", size=11, anchor="start")

d.save("j_reg_block.svg")
