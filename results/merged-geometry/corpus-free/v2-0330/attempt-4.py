import cadquery as cq
from cadquery.selectors import BoxSelector

# ---- dimensions (mm) -------------------------------------------------
H         = 60.0     # overall height
flange_r  = 21.0     # foot / base ring radius (stability)
flange_h  = 2.5      # foot ring thickness
r_bot     = 17.4     # outer body radius at foot
r_top     = 16.9     # outer body radius at rim (slight draft)
r_in      = 14.4     # inner cavity radius (wall 2.4 - 3.0)
floor_z   = 5.0      # inner floor height above the table

GROOVE_R   = 2.0     # grip flute cutter radius
GROOVE_N   = 14      # number of grip flutes
GROOVE_CR  = 18.35   # cutter centre radius (flute depth ~0.5-1.1)
GROOVE_Z0  = 5.0
GROOVE_LEN = 53.0    # flutes run z = 5 ... 58

# ---- outer body: revolved profile ------------------------------------
cup = (
    cq.Workplane("XZ")
    .polyline([
        (0, 0),
        (flange_r - 1.0, 0),
        (flange_r, 1.0),
        (flange_r, flange_h),
        (r_bot, flange_h),
        (r_top, H),
        (0, H),
    ])
    .close()
    .revolve()
)

# ---- hollow the cup --------------------------------------------------
cavity = cq.Workplane("XY").workplane(offset=floor_z).circle(r_in).extrude(H)
cup = cup.cut(cavity)

# ---- soften everything the fingers / needles touch -------------------
# inner floor fillet
cup = cup.edges(
    BoxSelector((-16, -16, floor_z - 0.4), (16, 16, floor_z + 0.4), boundingbox=True)
).fillet(3.0)
# foot ring -> body transition (outside) - inner circle only (r=17.4)
cup = cup.edges(
    BoxSelector((-19, -19, flange_h - 0.4), (19, 19, flange_h + 0.4), boundingbox=True)
).fillet(1.8)
# rim: outer and inner edge rounded
cup = cup.edges(
    BoxSelector((-18, -18, H - 0.5), (18, 18, H + 0.5), boundingbox=True)
).fillet(0.8)

# ---- vertical grip flutes around the body ----------------------------
for i in range(GROOVE_N):
    ang = 360.0 * i / GROOVE_N
    cyl = cq.Solid.makeCylinder(
        GROOVE_R, GROOVE_LEN, cq.Vector(GROOVE_CR, 0, GROOVE_Z0), cq.Vector(0, 0, 1)
    )
    cyl = cyl.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang)
    cup = cup.cut(cyl)

result = cup