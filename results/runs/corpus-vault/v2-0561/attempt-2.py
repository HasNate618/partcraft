import cadquery as cq

S = 0.45  # temporary diagnostic scale factor

# ---------------- dimensions (mm) ----------------
W = 520.0 * S        # overall width  (X)
D = 230.0 * S        # overall depth  (Y)
H = 85.0 * S         # overall height (Z)
TOP_T = 12.0 * S     # top plate thickness
WALL_T = 5.0 * S     # side / back wall thickness
LIP_H = 15.0 * S     # front lip height above the working surface
LIP_T = 12.0 * S     # front lip thickness (front to back)
NOTCH_W = 60.0 * S   # rear cable notch width
NOTCH_H = 20.0 * S   # rear cable notch height

TOP_Z = H - LIP_H
CAV_Z = TOP_Z - TOP_T

shell = cq.Workplane("XY").box(W, D, TOP_Z, centered=(True, True, False))
cavity = (
    cq.Workplane("XY")
    .box(W - 2 * WALL_T, D - WALL_T, CAV_Z, centered=(True, True, False))
    .translate((0.0, -WALL_T / 2.0, 0.0))
)
shell = shell.cut(cavity)

lip = (
    cq.Workplane("XY")
    .box(W, LIP_T, LIP_H, centered=(True, True, False))
    .translate((0.0, -(D - LIP_T) / 2.0, TOP_Z))
)
riser = shell.union(lip)

notch = (
    cq.Workplane("XY")
    .box(NOTCH_W, WALL_T + 20.0 * S, NOTCH_H, centered=(True, True, False))
    .translate((0.0, D / 2.0 - WALL_T / 2.0, 0.0))
)
riser = riser.cut(notch)

riser = riser.faces(">Z").edges("|X").fillet(2.5 * S)
junction = riser.edges("|X").filter(
    lambda e: abs(e.Center().z - TOP_Z) < 0.5 * S and e.Center().y < 0.0
)
riser = junction.fillet(3.0 * S)

result = riser