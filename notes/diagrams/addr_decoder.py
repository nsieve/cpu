# Block diagram of the address decoder (digital/ADDR_DEC.dig), for notes/hardware-design/address_decoder.md.
# Only the high byte is decoded, and the RAM is selected when neither of the others is.
# What it shows is checked by digital/tests/ADDR_DEC_tests.txt.

from draw import Diagram

d = Diagram(780, 300)

d.bus_bar(60, 30, 28, 240, "A15-A8")

d.box(200, 60, 200, 50, "ROM Select", "A15 NAND A14", size=12)
d.bus((88, 85), (200, 85))
d.box(200, 190, 200, 50, "MMIO Select", "high byte = 0xBF", size=12)
d.bus((88, 215), (200, 215))
d.box(480, 125, 160, 50, "RAM Select", "NAND of the other two", size=12)

d.wire((400, 85), (680, 85))
d.text(687, 85, "nROM_CS", size=12, anchor="start")
d.wire((440, 85), (440, 140), (480, 140), dot_start=True)
d.wire((400, 215), (680, 215))
d.text(687, 215, "nMMIO_CS", size=12, anchor="start")
d.wire((440, 215), (440, 160), (480, 160), dot_start=True)
d.wire((640, 150), (680, 150))
d.text(687, 150, "nRAM_CS", size=12, anchor="start")

d.save("addr_decoder_block.svg")
