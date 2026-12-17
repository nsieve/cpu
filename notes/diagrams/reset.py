# Block diagram of the reset (digital/RST_HARDWARE.dig and what RST / nRST do in each module),
# for notes/hardware-design/reset.md. The power-on RC is only on the breadboard; in CPU.dig
# Digital's Reset component does the same. Checked by digital/tests/RST_HARDWARE_tests.txt.

from draw import Diagram

d = Diagram(840, 390)

d.box(20, 172, 120, 46, "Reset Button", size=12)
d.wire((140, 195), (180, 195))
d.box(180, 165, 160, 60, "Power-on Reset", "(RC + 74HC14)", size=12)
d.wire((340, 195), (390, 195))
d.text(365, 183, "RST_IN", size=11)
d.box(390, 165, 140, 60, "Synchronizer", "(7474)", size=12)
d.signal(460, 165, "top", "CLK", size=11)

d.wire((530, 195), (600, 195), head=False)
d.text(564, 183, "RST, nRST", size=11)
d.wire((600, 50), (600, 340), head=False)
rows = [("Reset Buffer", "drives 0xC000"),
        ("Program Counter", "loads it, off the bus"),
        ("Control Unit", "EPROMs off, micro-PC to 0"),
        ("ALU", "clears A"),
        ("Register File", "clears B-F")]
for i, (name, what) in enumerate(rows):
    y = 50 + i * 72.5
    d.wire((600, y), (630, y))
    d.box(630, y - 24, 200, 48, name, what, size=12)

d.save("reset_block.svg")
