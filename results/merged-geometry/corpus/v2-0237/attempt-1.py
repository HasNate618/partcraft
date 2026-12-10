import cadquery as cq

# ------------------------------------------------------------------ parameters
H       = 115.0   # rim height above the base
R_TOP   = 62.0    # outer radius at the rim
R_BOT   = 42.0    # outer radius at the base
YC      = 34.0    # pot axis distance from the flat back plane (y = 0)
WALL    = 3.0     # wall thickness
BACK    = 5.0     # back plate thickness
FLOOR   = 3.0     # base thickness
LIP_H   = 6.0     # flared lip height
LIP_OUT = 3.0     # lip flare

TAB_W    = 34.0   # hanger tab width
TAB_BOT  = 100.0  # tab starts below the rim so it fuses into the back plate
TAB_TOP  = 149.0
CR       = 6.0    # tab top corner radius
HOLE_Z   = 126.0  # keyhole centre
HOLE_R   = 4.5    # keyhole entry radius (screw head passes through)
SLOT_W   = 5.0    # keyhole slot width (screw shank)
SLOT_TOP = 138.0  # slot top -> 11 mm of material above it


def box(x0, x1, y0, y1, z0, z1):
    """Axis aligned box between two corners."""
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


# --------------------------------------------- revolved body, flattened at back
outer = (cq.Workplane("XZ")
         .moveTo(0, 0)
         .lineTo(R_BOT, 0)
         .lineTo(R_TOP, H - LIP_H)
         .lineTo(R_TOP + LIP_OUT, H)
         .lineTo(0, H)
         .close()
         .revolve(360, (0, 0), (0, 1))
         .translate((0, YC, 0)))
outer = outer.intersect(box(-200, 200, 0, 400, -50, 400))

# ------------------------------------------------------------------ inner cavity
cavity = (cq.Workplane("XZ")
          .moveTo(0, FLOOR)
          .lineTo(R_BOT - WALL, FLOOR)
          .lineTo(R_TOP - WALL, H - LIP_H)
          .lineTo(R_TOP + LIP_OUT - WALL, H)
          .lineTo(R_TOP + LIP_OUT - WALL, H + 40)
          .lineTo(0, H + 40)
          .close()
          .revolve(360, (0, 0), (0, 1))
          .translate((0, YC, 0)))
cavity = cavity.intersect(box(-200, 200, BACK, 400, -50, 400))

pot = outer.cut(cavity)

# -------------------------------------------------------------------- hanger tab
tab2d = (cq.Workplane("XZ")
         .moveTo(-TAB_W / 2, TAB_BOT)
         .lineTo(-TAB_W / 2, TAB_TOP - CR)
         .threePointArc((-TAB_W / 2, TAB_TOP), (-TAB_W / 2 + CR, TAB_TOP))
         .lineTo(TAB_W / 2 - CR, TAB_TOP)
         .threePointArc((TAB_W / 2, TAB_TOP), (TAB_W / 2, TAB_TOP - CR))
         .lineTo(TAB_W / 2, TAB_BOT)
         .close())
tab = tab2d.extrude(BACK)
tab = tab.translate((0, -tab.val().BoundingBox().ymin, 0))   # force y = 0..BACK
pot = pot.union(tab)

# --------------------------------------------------------------- keyhole cut-out
hole = cq.Workplane("XZ").center(0, HOLE_Z).circle(HOLE_R).extrude(30)
hole = hole.translate((0, -hole.val().BoundingBox().ymin - 10, 0))
slot = box(-SLOT_W / 2, SLOT_W / 2, -10, 20, HOLE_Z, SLOT_TOP)
pot = pot.cut(hole.union(slot))

# ---------------------------------------------------------------- drain holes
drain = (cq.Workplane("XY")
         .pushPoints([(0.0, 22.0), (-12.0, 30.0), (12.0, 30.0)])
         .circle(2.25)
         .extrude(FLOOR + 4)
         .translate((0, 0, -2)))
pot = pot.cut(drain)

result = pot