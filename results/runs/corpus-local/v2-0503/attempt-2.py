import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
W      = 90.0    # width across the shelf (Y)
BASE_L = 130.0   # base depth running under the sleeves (X)
BASE_T = 6.0     # base thickness
H      = 180.0   # back wall height
T_TOP  = 10.0    # wall thickness at the top
T_BOT  = 22.0    # wall thickness at the root (stiff, no gussets needed)

# ---------------- main L / wedge body ----------------
# profile drawn in the XZ plane: (X, Z) pairs, extruded across Y
prof = [
    (0.0, 0.0),
    (0.0, H),
    (T_TOP, H),
    (T_BOT, BASE_T),
    (BASE_L, BASE_T),
    (BASE_L, 0.0),
]
body = (
    cq.Workplane("XZ")
    .polyline(prof)
    .close()
    .extrude(W / 2.0, both=True)
)

# rounded outer vertical corners
body = body.edges("|Z").fillet(4.0)

# ---------------- grip grooves on the leaning face ----------------
dx = T_BOT - T_TOP            # 12
dz = H - BASE_T               # 174
face_nrm = (dz, 0.0, dx)      # outward normal of the leaning face

gw = cq.Workplane(
    cq.Plane(origin=(T_BOT, 0.0, BASE_T), xDir=(0.0, 1.0, 0.0), normal=face_nrm)
)
for y in (25.0, 60.0, 95.0, 130.0, 158.0):
    gw = gw.moveTo(0.0, y).rect(66.0, 4.0)
grooves = gw.extrude(1.6, both=True)
body = body.cut(grooves)

# ---------------- felt pad recess in the base top ----------------
pad = (
    cq.Workplane("XY", origin=(0.0, 0.0, BASE_T + 0.5))
    .moveTo(82.0, 0.0)
    .rect(80.0, 64.0)
    .extrude(-2.0)
)
body = body.cut(pad)

# ---------------- non-slip rubber foot pockets in the underside ----------------
feet = cq.Workplane("XY", origin=(0.0, 0.0, -0.5))
for (fx, fy) in ((15.0, 32.0), (15.0, -32.0), (115.0, 32.0), (115.0, -32.0)):
    feet = feet.moveTo(fx, fy).rect(15.0, 15.0)
feet = feet.extrude(2.1)
body = body.cut(feet)

# soften the top contact edge so sleeves are not scuffed
body = body.faces(">Z").edges(">X").fillet(1.5)

result = body