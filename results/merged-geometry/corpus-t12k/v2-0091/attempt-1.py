import cadquery as cq
from cadquery import Vector

# ---------- parameters (mm) ----------
R_OUT     = 31.0     # cup outer radius  -> 62 mm diameter
WALL      = 3.0
HEIGHT    = 95.0     # cup height from wall plate base
BOT       = 4.0      # floor thickness
PLATE_T   = 7.0      # back plate thickness (stands off the wall)
PLATE_W   = 54.0
PLATE_TOP = 112.0
OVERLAP   = 1.5      # how far the cup bites into the back plate
CY        = PLATE_T + R_OUT - OVERLAP   # 36.5  cup axis distance from wall
FLAT_Y    = PLATE_T + 3.5               # flat inner back of the cavity

# ---------- cup outer body (rounded base edge) ----------
outer = cq.Workplane("XY").center(0, CY).circle(R_OUT).extrude(HEIGHT)
outer = outer.faces("<Z").edges().fillet(3.0)

# ---------- cup cavity (D-shaped: flat inner back so the wall stays thick) ----------
cav = (
    cq.Workplane("XY")
    .workplane(offset=BOT)
    .center(0, CY)
    .circle(R_OUT - WALL)
    .extrude(HEIGHT)
)
back_block = (
    cq.Workplane("XY")
    .box(300, 100, 400, centered=(True, False, False))
    .translate((0, FLAT_Y - 100, -100))
)
cav = cav.cut(back_block)
cup = outer.cut(cav)

# ---------- back plate with upper mounting tab ----------
plate = cq.Workplane("XY").box(PLATE_W, PLATE_T, PLATE_TOP, centered=(True, False, False))

body = cup.union(plate)

# ---------- keyhole-free: two screw holes with countersunk heads ----------
HOLE_R = 2.3
for x in (-17.0, 17.0):
    z = 104.0
    body = body.cut(
        cq.Solid.makeCylinder(HOLE_R, PLATE_T + 2.0, Vector(x, -1.0, z), Vector(0, 1, 0))
    )
    body = body.cut(
        cq.Solid.makeCone(HOLE_R, 4.5, 3.5, Vector(x, PLATE_T - 3.0, z), Vector(0, 1, 0))
    )

result = body