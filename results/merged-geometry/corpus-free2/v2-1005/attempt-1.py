import cadquery as cq

# ---- parameters (mm) ----
L, W, T = 70.0, 30.0, 5.0        # plate length, width, thickness
SLOT_W, SLOT_L = 6.0, 40.0       # slot width, overall slot length
HOLE_D = 4.0                     # side hole diameter
CORNER_R = 2.0                   # corner fillet radius
HOLE_X = 27.0                    # hole positions along the length

# ---- base plate with filleted corners ----
plate = (
    cq.Workplane("XY")
    .box(L, W, T, centered=(True, True, True))
    .edges("|Z")
    .fillet(CORNER_R)
)

# ---- central stadium slot (rectangle + two end arcs) ----
c2c = SLOT_L - SLOT_W            # centre-to-centre distance of the end arcs
cut_h = T + 4.0

slot_tool = (
    cq.Workplane("XY")
    .rect(c2c, SLOT_W)
    .extrude(cut_h)
    .union(
        cq.Workplane("XY")
        .pushPoints([(-c2c / 2.0, 0.0), (c2c / 2.0, 0.0)])
        .circle(SLOT_W / 2.0)
        .extrude(cut_h)
    )
    .translate((0, 0, -cut_h / 2.0))
)

# ---- two 4 mm side holes through the thickness ----
hole_tool = (
    cq.Workplane("XY")
    .pushPoints([(-HOLE_X, 0.0), (HOLE_X, 0.0)])
    .circle(HOLE_D / 2.0)
    .extrude(cut_h)
    .translate((0, 0, -cut_h / 2.0))
)

result = plate.cut(slot_tool).cut(hole_tool)