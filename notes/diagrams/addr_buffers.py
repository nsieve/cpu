# Block diagram of the address buffers (digital/addr_buffer.dig), for notes/hardware-design/address_buffers.md.
# Two buffers with fixed inputs, and the IR's low byte passing straight through.
# What it shows is checked by digital/tests/addr_buffer_tests.txt.

from draw import Diagram

d = Diagram(760, 320)

d.bus_bar(640, 30, 28, 260, "16-bit Address Bus")

d.text(110, 80, "0x00", size=13)
d.bus((140, 80), (300, 80))
d.box(300, 55, 170, 50, "Address High Buffer", size=12)
d.signal(385, 55, "top", "nHBA_OE", size=11)
d.bus((470, 80), (640, 80))
d.text(555, 64, "A15-A8", size=11)

d.text(110, 155, "IR low byte", size=12)
d.text(110, 170, "(AB_L)", size=11)
d.bus((160, 162), (640, 162))
d.text(400, 146, "A7-A0 (passes straight through)", size=11)

d.text(110, 240, "0xC000", size=13)
d.bus((150, 240), (300, 240))
d.box(300, 215, 170, 50, "Reset Buffer", size=12)
d.signal(385, 265, "bottom", "nRST", size=11)
d.bus((470, 240), (640, 240))
d.text(555, 224, "A15-A0", size=11)

d.save("addr_buffers_block.svg")
