import cadquery as cq

# ---------------- parameters (mm) ----------------
W       = 50.0    # overall width  (X)
H       = 80.0    # overall height (Z)
CAV_D   = 60.0    # cup cavity depth (Y)
T_SIDE  = 3.0     # side walls
T_FRONT = 3.0     # front wall
T_BACK  = 6.0     # back wall = mounting flange thickness
T_BASE  = 4.0     # base thickness
R_OUT   = 5.0     # outer vertical corner radius

back_y  = -T_BACK                  # back face against the wall
front_y = CAV_D + T_FRONT          # front face
total_d = front_y - back_y

# ---------------- 1. outer block, rounded vertical corners ----------------
body = (
    cq.Workplane("XY")
    .box(W, total_d, H, centered=(True, False, False))
    .translate((0.0, back_y, 0.0))
    .edges("|Z")
    .fillet(R_OUT)
)

# ---------------- 2. cup cavity, open at the top ----------------
cavity = (
    cq.Workplane("XY")
    .box(W - 2.0 * T_SIDE, CAV_D, H, centered=(True, False, False))
    .translate((0.0, 0.0, T_BASE))
)
body = body.cut(cavity)

# ---------------- 3. three M4 mounting holes through the back flange ----------------
holes = [(0.0, 68.0), (-16.0, 12.0), (16.0, 12.0)]
for x, z in holes:
    # 4 mm through hole, drilled from the wall side
    pin = cq.Solid.makeCylinder(
        2.0, T_BACK + 6.0, cq.Vector(x, back_y - 3.0, z), cq.Vector(0, 1, 0)
    )
    body = body.cut(cq.Workplane(obj=pin))
    # 8 mm x 3 mm counterbore on the inside face so screw heads sit flush
    cbore = cq.Solid.makeCylinder(
        4.0, 4.0, cq.Vector(x, -3.0, z), cq.Vector(0, 1, 0)
    )
    body = body.cut(cq.Workplane(obj=cbore))

# ---------------- 4. interior base fillet + rounded top rim ----------------
base_edges = body.edges(
    cq.selectors.BoxSelector((-23.0, -1.0, 3.5), (23.0, 61.0, 4.5))
)
body = base_edges.fillet(3.0)

rim_edges = body.edges(
    cq.selectors.BoxSelector((-26.0, -7.0, 79.5), (26.0, 64.0, 80.5))
)
rim_edges = body.edges(
    cq.selectors.BoxSelector((-26.0, -7.0, 79.5), (26.0, 64.0, 80.5))
)
# rim kept crisp at 3 mm wall thickness (fillet/chamfer on the mixed
# line/arc rim loop is not robust in OCC), base fillet only:
body = body

result = body