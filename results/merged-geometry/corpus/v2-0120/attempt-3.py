import cadquery as cq

# ---------------- parameters (mm) ----------------
OUT_W, OUT_D = 185.0, 140.0   # outer footprint of the frame
HEIGHT       = 45.0           # overall height
CORNER       = 18.0           # outer corner radius
FLOOR        = 8.0            # solid base ring thickness
WALL_OUT     = 4.0            # outer wall thickness
WALL_IN      = 3.5            # inner wall (rim the bag drapes over)
GAP_TOP      = 6.0            # bag slot width at the top
GAP_BOT      = 1.5            # bag slot width at the bottom (pinch)
TOP_R        = 1.2            # rounding on the rim / top edges
BOT_R        = 1.5            # rounding on the base edge

# insets measured inward from the outer face
i_gap_top = WALL_OUT                    # 4.0   outer wall inner face, top
i_in_out  = WALL_OUT + GAP_TOP          # 10.0  inner wall outer face
i_in_in   = i_in_out + WALL_IN          # 13.5  inner wall inner face / opening
i_gap_bot = i_in_out - GAP_BOT          # 8.5   outer wall inner face, bottom


def rrect(w, d, r, h):
    """rounded-rectangle prism, z = 0 .. h"""
    return cq.Workplane("XY").rect(w, d).extrude(h).edges("|Z").fillet(r)


def top_wire(w, d, r, h):
    """outer boundary wire of the top face of a rounded-rectangle prism"""
    s = rrect(w, d, r, h)
    f = max(s.faces(">Z").vals(), key=lambda x: x.Area())
    return f.outerWire()


# 1. outer body, base edge rounded for a clean first layer
body = rrect(OUT_W, OUT_D, CORNER, HEIGHT).edges("<Z").fillet(BOT_R).val()

# 2. tapered slot the bag is wedged into: 6 mm wide at the rim, 1.5 mm at the base
slot_outer = cq.Solid.makeLoft(
    [
        top_wire(OUT_W - 2 * i_gap_bot, OUT_D - 2 * i_gap_bot, CORNER - i_gap_bot, FLOOR),
        top_wire(OUT_W - 2 * i_gap_top, OUT_D - 2 * i_gap_top, CORNER - i_gap_top, HEIGHT),
    ],
    ruled=True,
)
slot = slot_outer.cut(
    rrect(OUT_W - 2 * i_in_out, OUT_D - 2 * i_in_out, CORNER - i_in_out, HEIGHT).val()
)

# 3. the opening the bag hangs down through
opening = rrect(OUT_W - 2 * i_in_in, OUT_D - 2 * i_in_in, CORNER - i_in_in, HEIGHT).val()

result = body.cut(slot, opening)
result = cq.Workplane("XY").add(result)
result = result.faces(">Z").edges().fillet(TOP_R)
result = result.clean()