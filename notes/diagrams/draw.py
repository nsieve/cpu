# ==============================================================================
# Block diagrams for the module docs: small helpers that write SVG
# ==============================================================================
# Same style as the README's block diagram: white boxes with black outlines, hollow
# arrows for buses (8 or 16 bits) and thin arrows for single signals.
#
# Each module has its own script next to this one (alu.py, ...), which draws with a
# Diagram and saves it into notes/Attachments/<module>_block.svg:
#
#   python3 notes/diagrams/alu.py
#
# rsvg-convert can turn an SVG into a PNG to look at it:
#   rsvg-convert -z 1.5 notes/Attachments/alu_block.svg -o /tmp/alu.png
# ==============================================================================

import os

FONT = "Arial, Helvetica, 'Liberation Sans', sans-serif"
ATTACHMENTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Attachments")

BUS_OUT = 12      # width of a hollow bus arrow (outline)
BUS_IN = 9.4      # width of its white inside
HEAD = 13         # length of a bus arrowhead
LINE = 1.3        # outline width of the boxes


class Diagram:
    def __init__(self, width, height):
        self.w, self.h = width, height
        self.shapes = []      # boxes, text, thin arrows
        self.buses = []       # (points, arrow at the end) drawn in two passes so junctions merge
        self.heads = []

    # ---- shapes --------------------------------------------------------------

    def box(self, x, y, w, h, *lines, size=13.5):
        """A box with one or more centred lines of text."""
        self.shapes.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#ffffff" '
                           f'stroke="#000000" stroke-width="{LINE}"/>')
        self.text_block(x + w / 2, y + h / 2, lines, size)

    def trapezoid(self, points, *lines, size=13.5, cx=None, cy=None):
        """A mux: give the 4 corners. The text goes in the middle (or at cx, cy)."""
        pts = " ".join(f"{px},{py}" for px, py in points)
        self.shapes.append(f'<polygon points="{pts}" fill="#ffffff" stroke="#000000" '
                           f'stroke-width="{LINE}" stroke-linejoin="miter"/>')
        if cx is None:
            cx = sum(p[0] for p in points) / 4
            cy = sum(p[1] for p in points) / 4
        self.text_block(cx, cy, lines, size)

    def alu(self, x, y, w, h, *lines, notch=0.2, size=13.5):
        """The usual ALU shape: two inputs on top, separated by a V-shaped notch, and the
        output at the bottom. (x, y, w, h) is its bounding box. Returns the x of the left
        input, the x of the right input and the x of the output, all at the middle."""
        nw = w * notch                      # width of the notch
        bx = w * 0.2                        # how much the bottom is narrower on each side
        mid = x + w / 2
        pts = [(x, y), (mid - nw / 2, y), (mid, y + h * 0.28), (mid + nw / 2, y),
               (x + w, y), (x + w - bx, y + h), (x + bx, y + h)]
        self.trapezoid_points(pts)
        self.text_block(mid, y + h * 0.62, lines, size)
        left_in = (x + mid - nw / 2) / 2
        right_in = (mid + nw / 2 + x + w) / 2
        return left_in, right_in, mid

    def alu_right(self, x, y, w, h, *lines, notch=0.2, size=13.5):
        """The same shape turned to point right: the two inputs on the left side, the output
        on the right. Returns the y of the top input, the y of the bottom input and the y
        of the output."""
        nh = h * notch
        by = h * 0.2
        mid = y + h / 2
        pts = [(x, y), (x + w, y + by), (x + w, y + h - by), (x, y + h),
               (x, mid + nh / 2), (x + w * 0.28, mid), (x, mid - nh / 2)]
        self.trapezoid_points(pts)
        self.text_block(x + w * 0.62, mid, lines, size)
        return (y + mid - nh / 2) / 2, (mid + nh / 2 + y + h) / 2, mid

    def trapezoid_points(self, points):
        pts = " ".join(f"{px},{py}" for px, py in points)
        self.shapes.append(f'<polygon points="{pts}" fill="#ffffff" stroke="#000000" '
                           f'stroke-width="{LINE}" stroke-linejoin="miter"/>')

    def text_block(self, cx, cy, lines, size):
        step = size * 1.25
        top = cy - step * (len(lines) - 1) / 2
        for i, line in enumerate(lines):
            self.text(cx, top + step * i, line, size=size)

    def text(self, x, y, s, size=12, anchor="middle", rotate=None):
        """Text centred vertically on y."""
        s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        tr = f' transform="rotate({rotate} {x} {y})"' if rotate else ""
        self.shapes.append(f'<text x="{x}" y="{y + size * 0.36:.2f}" text-anchor="{anchor}" '
                           f'font-size="{size}" fill="#000000"{tr}>{s}</text>')

    def bus_bar(self, x, y, w, h, label):
        """A vertical bus, like the ones in the README's diagram."""
        self.shapes.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#ffffff" '
                           f'stroke="#000000" stroke-width="{LINE}"/>')
        self.text(x + w / 2, y + h / 2, label, size=13, rotate=-90)

    # ---- arrows --------------------------------------------------------------

    def bus(self, *points, head=True):
        """A hollow arrow along the points (horizontal and vertical segments).
        The arrowhead ends exactly at the last point."""
        pts = list(points)
        if head:
            (x0, y0), (x1, y1) = pts[-2], pts[-1]
            dx = (x1 > x0) - (x1 < x0)
            dy = (y1 > y0) - (y1 < y0)
            base = (x1 - dx * HEAD, y1 - dy * HEAD)
            pts[-1] = base
            half = BUS_OUT
            if dx:
                tri = [(x1, y1), (base[0], y1 - half), (base[0], y1 + half)]
            else:
                tri = [(x1, y1), (x1 - half, base[1]), (x1 + half, base[1])]
            self.heads.append((tri, base, (dx, dy)))
        self.buses.append(pts)

    def wire(self, *points, head=True, dot_start=False):
        """A thin line along the points, with a small arrowhead at the end."""
        d = " ".join(f"{'M' if i == 0 else 'L'} {x} {y}" for i, (x, y) in enumerate(points))
        marker = ' marker-end="url(#tip)"' if head else ""
        self.shapes.append(f'<path d="{d}" fill="none" stroke="#000000" stroke-width="1.3"{marker}/>')
        if dot_start:
            x, y = points[0]
            self.shapes.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#000000"/>')

    def signal(self, x, y, side, label, length=28, size=12):
        """A control signal coming into a box at (x, y) from `side` (top, bottom, left, right),
        with its name at the far end of the arrow."""
        dx, dy = {"top": (0, -1), "bottom": (0, 1), "left": (-1, 0), "right": (1, 0)}[side]
        sx, sy = x + dx * length, y + dy * length
        self.wire((sx, sy), (x, y))
        if side == "top":
            self.text(sx, sy - 9, label, size=size)
        elif side == "bottom":
            self.text(sx, sy + 9, label, size=size)
        elif side == "left":
            self.text(sx - 5, sy, label, size=size, anchor="end")
        else:
            self.text(sx + 5, sy, label, size=size, anchor="start")

    # ---- output --------------------------------------------------------------

    def svg(self):
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}" font-family="{FONT}">',
               '<defs><marker id="tip" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="9" '
               'markerHeight="9" markerUnits="userSpaceOnUse" orient="auto">'
               '<path d="M0,1 L10,5 L0,9 z" fill="#000"/></marker></defs>',
               f'<rect x="0" y="0" width="{self.w}" height="{self.h}" fill="#ffffff"/>']
        # buses: all the black outlines first, then all the white insides, so that where
        # two buses meet they look like one
        for width, colour in ((BUS_OUT, "#000000"), (BUS_IN, "#ffffff")):
            for pts in self.buses:
                d = " ".join(f"{'M' if i == 0 else 'L'} {x} {y}" for i, (x, y) in enumerate(pts))
                out.append(f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width}" '
                           f'stroke-linejoin="miter" stroke-linecap="butt"/>')
        for tri, base, (dx, dy) in self.heads:
            pts = " ".join(f"{x},{y}" for x, y in tri)
            out.append(f'<polygon points="{pts}" fill="#ffffff" stroke="#000000" '
                       f'stroke-width="{LINE}" stroke-linejoin="miter"/>')
            # cover the line between the bus and its head
            bx, by = base
            if dx:
                seg = f"M {bx - dx * 1.5} {by} L {bx + dx * 2} {by}"
            else:
                seg = f"M {bx} {by - dy * 1.5} L {bx} {by + dy * 2}"
            out.append(f'<path d="{seg}" fill="none" stroke="#ffffff" stroke-width="{BUS_IN}" '
                       f'stroke-linecap="butt"/>')
        out += self.shapes
        out.append("</svg>")
        return "\n".join(out) + "\n"

    def save(self, name):
        path = os.path.normpath(os.path.join(ATTACHMENTS, name))
        with open(path, "w") as f:
            f.write(self.svg())
        print(f"wrote {path}")
