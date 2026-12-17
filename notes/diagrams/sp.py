# Block diagram of the stack pointer (digital/SP.dig), for notes/hardware-design/stack_pointer.md.
# Same layout as pc.py: it loads from the address bus and drives the address bus (left) or one
# byte at a time the data bus (right). What it shows is checked by digital/tests/SP_tests.txt.

from draw import Diagram

d = Diagram(820, 510)

d.bus_bar(60, 40, 28, 440, "16-bit Address Bus")
d.bus_bar(730, 40, 28, 440, "8-bit Data Bus")

d.box(290, 80, 240, 70, "Stack Pointer")
d.signal(320, 80, "top", "nSP_INC", size=11)
d.signal(385, 80, "top", "SP_DIR", size=11)
d.signal(475, 80, "top", "Load: nSP_LD OR CLK", size=11)
d.bus((88, 115), (290, 115))

d.bus((410, 255), (260, 255))
d.box(140, 230, 120, 50, "Buffer")
d.signal(200, 230, "top", "nSP_OE", size=11)
d.bus((140, 255), (88, 255))

d.bus((410, 323), (560, 323))
d.box(560, 300, 120, 46, "Buffer (SPL)", size=12)
d.signal(620, 300, "top", "nSPL_OE", size=11)
d.bus((680, 323), (730, 323))

d.bus((410, 150), (410, 403), (560, 403))
d.box(560, 380, 120, 46, "Buffer (SPH)", size=12)
d.signal(620, 426, "bottom", "nSPH_OE", size=11)
d.bus((680, 403), (730, 403))

d.save("sp_block.svg")
