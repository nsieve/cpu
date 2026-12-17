# Block diagram of the instruction register (digital/IR.dig), for notes/hardware-design/instregister.md.
# The top of instdec.py, with the loads. What it shows is checked by digital/tests/IR_tests.txt.

from draw import Diagram

d = Diagram(900, 330)

d.box(250, 30, 300, 50, "Program ROM")
d.bus((400, 80), (400, 105), (310, 105), (310, 140))
d.bus((400, 105), (490, 105), (490, 140))
d.text(410, 93, "16 bits", size=11, anchor="start")

d.box(240, 140, 140, 60, "IR High Byte", "[15:8]", size=13)
d.signal(240, 170, "left", "nIRH_LD", length=40, size=11)
d.box(420, 140, 140, 60, "IR Low Byte", "[7:0]", size=13)
d.signal(535, 140, "top", "nIRL_LD", size=11)

d.bus((310, 200), (310, 250))
d.text(310, 268, "Opcode, to the Control Unit", size=11)
d.text(310, 283, "([10:8] also to the Register File)", size=11)
d.wire((470, 200), (470, 250))
d.text(470, 268, "[7:5], to the", size=11)
d.text(470, 283, "Register File", size=11)

d.bus((560, 170), (600, 170), (600, 135), (640, 135))
d.bus((600, 170), (600, 205), (640, 205))
d.box(640, 110, 110, 50, "Buffer")
d.signal(695, 110, "top", "nIRD_OE", size=11)
d.box(640, 180, 110, 50, "Buffer")
d.signal(695, 230, "bottom", "nIRA_OE", size=11)
d.bus((750, 135), (790, 135))
d.text(797, 135, "Data Bus", size=12, anchor="start")
d.bus((750, 205), (790, 205))
d.text(797, 199, "Address Bus", size=12, anchor="start")
d.text(797, 214, "(low byte)", size=11, anchor="start")

d.save("ir_block.svg")
