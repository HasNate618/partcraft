import cadquery as cq

# ---------------- dimensions (mm) ----------------
W = 520.0        # overall width  (X)
D = 230.0        # overall depth  (Y)
H = 85.0         # overall height (Z) = desk to top of lip
TOP_T = 12.0     # top plate thickness
WALL_T = 5.0     # side / back wall thickness
LIP_H = 15.0     # front lip height above the working surface
LIP_T = 12.0     # front lip thickness (front to back)
NOTCH_W = 60.0   # rear cable notch width
NOTCH_H = 20.0   # rear cable notch height

TOP_Z = H - LIP_H             # 70 -> working top surface
CAV_Z = TOP_Z - TOP_T         # 58 -> clearance under the shelf

# ---- shell: solid slab minus the open-fronted cavity ----
shell = cq.Workplane("XY").box(W, D, TOP_Z, centered=(True, True, False))
cavity = (
    cq.Workplane("XY")
    .box(W - 2 * WALL_T, D - WALL_T, CAV_Z, centered=(True, True, False))
    .translate((0.0, -WALL_T / 2.0, 0.0))
)
shell = shell.cut(cavity)

# ---- front lip, flush with the front face ----
lip = (
    cq.Workplane("XY")
    .box(W, LIP_T, LIP_H, centered=(True, True, False))
    .translate((0.0, -(D - LIP_T) / 2.0, TOP_Z))
)
riser = shell.union(lip)

# ---- rear cable notch through the back wall, open to the desk ----
notch = (
    cq.Workplane("XY")
    .box(NOTCH_W, WALL_T + 20.0, NOTCH_H, centered=(True, True, False))
    .translate((0.0, D / 2.0 - WALL_T / 2.0, 0.0))
)
riser = riser.cut(notch)

# ---- edge treatment ----
# lip top edges
riser = riser.faces(">Z").edges("|X").fillet(2.5)

# concave junction between lip and working surface
junction = riser.edges("|X").filter(
    lambda e: abs(e.Center().z - TOP_Z) < 0.5 and e.Center().y < 0.0
)
riser = junction.fillet(3.0)

# internal vertical corners of the cavity (side walls to back wall)
vert = riser.edges("|Z").filter(
    lambda e: abs(abs(e.Center().x) - (W / 2.0 - WALL_T)) < 0.5
    and abs(e.Center().y - (D / 2.0 - WALL_T)) < 0.5
)
riser = vert.fillet(3.0)

# ceiling to back wall junction
ceil = riser.edges("|X").filter(
    lambda e: abs(e.Center().z - CAV_Z) < 0.5
    and abs(e.Center().y - (D / 2.0 - WALL_T)) < 0.5
)
riser = ceil.fillet(3.0)

result = riser