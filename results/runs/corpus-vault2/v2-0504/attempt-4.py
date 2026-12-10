import cadquery as cq

# ---------------- parameters (mm) ----------------
BASE_X, BASE_Y, BASE_H = 140.0, 110.0, 8.0
BASE_R = 16.0

BLADE_W = 96.0          # blade width (X)
BLADE_T = 22.0          # blade thickness (Y)
NECK_Y = 14.0           # blade centre line
NECK_Z0 = 3.0           # buried in the base
BEND_Z = 104.0          # where the blade starts leaning back
TILT = 12.0             # lean angle

LIP_V0, LIP_V1 = 33.0, 45.0    # lip position along the tilted face
LIP_U = 12.0                   # lip depth
LIP_W = 60.0                   # lip width
TOP_V = 130.0                  # length of the tilted section
RAIL_W, RAIL_U = 6.0, 5.0

# ---------------- base ----------------
base = cq.Workplane("XY").box(BASE_X, BASE_Y, BASE_H, centered=(True, True, False))
base = base.edges("|Z").fillet(BASE_R)
base = base.faces(">Z").fillet(3.0)
base = base.faces("<Z").chamfer(1.0)

# ---------------- straight part of the neck ----------------
neck = (
    cq.Workplane("XY")
    .box(BLADE_W, BLADE_T, BEND_Z - NECK_Z0, centered=(True, True, False))
    .translate((0, NECK_Y, NECK_Z0))
)

# ---------------- leaning section (built flat, then leaned) ----------------
lean = cq.Workplane("XY").box(BLADE_W, BLADE_T, TOP_V, centered=(True, True, False))

# retaining lip: phone bottom edge sits on its upper face
lean = lean.union(
    cq.Workplane("XY")
    .box(LIP_W, LIP_U, LIP_V1 - LIP_V0, centered=(True, True, False))
    .translate((0, -LIP_U / 2, LIP_V0))
)
# side rails keep the phone centred
for sx in (-1, 1):
    lean = lean.union(
        cq.Workplane("XY")
        .box(RAIL_W, RAIL_U, TOP_V - LIP_V1, centered=(True, True, False))
        .translate((sx * (BLADE_W / 2 - RAIL_W / 2), -RAIL_U / 2, LIP_V1))
    )

# cable notch through the middle of the lip
lean = lean.cut(
    cq.Workplane("XY").box(14, 40, LIP_V1 - LIP_V0 + 4, centered=(True, True, False)).translate((0, -2, LIP_V0 - 2))
)

lean = lean.rotate((0, 0, 0), (1, 0, 0), -TILT)
lean = lean.translate((0, NECK_Y, BEND_Z))

result = base.union(neck).union(lean)