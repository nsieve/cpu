# Block diagram of the control unit (digital/CTRLUNIT.dig), for notes/hardware-design/controlunit.md.
# The opcode, the micro-PC and the flags are the address of the 3 EPROMs.
# What it shows is checked by digital/tests/CTRLUNIT_tests.txt.

from draw import Diagram

d = Diagram(840, 340)

d.box(460, 50, 160, 220, "Microcode", "3 EPROMs", "(64K x 16 each)", size=13)
d.signal(540, 50, "top", "Output enable: nRST", size=11)

d.text(250, 90, "Opcode (IR [15:8])", size=12, anchor="end")
d.bus((260, 90), (460, 90))
d.text(420, 74, "A7-A0", size=11)
d.text(250, 150, "Z, C, N, V (Status Register)", size=12, anchor="end")
d.bus((260, 150), (460, 150))
d.text(420, 134, "A15-A12", size=11)

d.box(260, 200, 140, 60, "Micro-PC", "(74163)", size=13)
d.signal(260, 215, "left", "Clear: nMPC_RST AND nRST", length=30, size=11)
d.signal(260, 245, "left", "Count: nHALT", length=30, size=11)
d.bus((400, 230), (460, 230))
d.text(428, 212, "A11-A8", size=11)

d.bus((620, 160), (720, 160))
d.text(727, 154, "45 control bits", size=12, anchor="start")
d.text(727, 169, "(to every module)", size=11, anchor="start")
d.box(630, 230, 130, 44, "Pull Resistors", size=12)
d.wire((695, 230), (695, 168))

d.save("controlunit_block.svg")
