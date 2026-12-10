import cadquery as cq

# Slim tapered desk-plant pot for the gap between two monitors.
H = 105.0          # overall height
BASE = 4.5         # bottom thickness
WALL = 2.8         # wall thickness

# Outer footprint: narrow at the base, slightly wider at the rim.
OBW, OBD = 37.0, 75.0
OTW, OTD = 44.0, 82.0
OBR, OTR = 7.0, 10.0

# Inner cavity is the outer profile inset by the wall thickness.
IBW, IBD = OBW - 2.0 * WALL, OBD - 2.0 * WALL
ITW, ITD = OTW - 2.0 * WALL, OTD - 2.0 * WALL
IBR, ITR = OBR - WALL, OTR - WALL


def rounded_rect_wire(w, d, r, z):
    """A rounded-rectangle wire in a horizontal plane at height z."""
    x = w / 2.0 - r
    y = d / 2.0 - r
    wp = (
        cq.Workplane("XY")
        .moveTo(-x, -d / 2.0)
        .lineTo(x, -d / 2.0)
        .radiusArc((w / 2.0, -y), r)
        .lineTo(w / 2.0, y)
        .radiusArc((x, d / 2.0), r)
        .lineTo(-x, d / 2.0)
        .radiusArc((-w / 2.0, y), r)
        .lineTo(-w / 2.0, -y)
        .radiusArc((-x, -d / 2.0), r)
        .wire()
    )
    return wp.val().translate(cq.Vector(0, 0, z))

# Outer body by lofting a slightly larger rounded rectangle at the rim.
outer = cq.Solid.makeLoft(
    [
        rounded_rect_wire(OBW, OBD, OBR, 0.0),
        rounded_rect_wire(OTW, OTD, OTR, H),
    ],
    ruled=True,
)

# Inner cavity, extended above the rim so the top is cleanly open.
cavity = cq.Solid.makeLoft(
    [
        rounded_rect_wire(IBW, IBD, IBR, BASE),
        rounded_rect_wire(ITW, ITD, ITR, H + 8.0),
    ],
    ruled=True,
)

pot = outer.cut(cavity)

# Central drainage hole through the base.
drain = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .circle(3.5)
    .extrude(BASE + 2.0)
)
pot = pot.cut(drain.val())

# Soften the bottom outside edge so it sits nicely on a desk.
bottom_edges = pot.edges(cq.selectors.BoxSelector((-30, -50, -0.5), (30, 50, 0.5)))
pot = pot.fillet(1.2, bottom_edges)

result = cq.Workplane("XY").add(pot)