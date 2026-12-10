import cadquery as cq

H = 85.0
R_BOT = 32.0
R_TOP = 38.0
WALL = 3.0
FLOOR = 4.0
TAPER = (R_TOP - R_BOT) / H


def r_out(z):
    return R_BOT + TAPER * z


# ---- outer body: tapered frustum -------------------------------------------
body = (
    cq.Workplane("XY")
    .circle(r_out(0))
    .workplane(offset=H)
    .circle(r_out(H))
    .loft()
)

# ---- cavity cutter: tapered, floor at z = FLOOR, open above the rim ---------
z1 = H + 12.0
cav = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .circle(r_out(FLOOR) - WALL)
    .workplane(offset=z1 - FLOOR)
    .circle(r_out(z1) - WALL)
    .loft()
)
# round the cutter's bottom edge -> rounded inner floor-to-wall transition
cav = cav.faces("<Z").edges().fillet(3.0)

cup = body.cut(cav)

# ---- rim round-over --------------------------------------------------------
cup = cup.faces(">Z").edges().fillet(1.4)

# ---- outer bottom fillet ---------------------------------------------------
cup = cup.faces("<Z").edges().fillet(6.0)

# ---- foot recess in the underside (less warp, stable ring footprint) -------
cup = cup.cut(
    cq.Workplane("XY").workplane(offset=-1.0).circle(20.0).extrude(2.5)
)

# ---- brush-rest notch in the rim (+X side) ---------------------------------
notch = cq.Workplane("XY").add(
    cq.Solid.makeCylinder(11.0, 60.0, cq.Vector(5, 0, 86), cq.Vector(1, 0, 0))
)
cup = cup.cut(notch)

result = cup