import cadquery as cq

# ---------------- parameters (mm) ----------------
L, D = 115.0, 95.0      # footprint (width x depth)
H = 140.0               # height at the back wall
T = 3.5                 # wall thickness
FLOOR = 5.0             # floor thickness
R = 14.0                # outer vertical corner radius
DIV_T = 3.5             # divider thickness
DIV_X = 18.5            # divider offset from centre
FRONT_H = 92.0          # front lip height (approximate)

# ---------------- outer shell ----------------
outer = (
    cq.Workplane("XY")
    .rect(L, D)
    .extrude(H)
    .edges("|Z")
    .fillet(R)
)

cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(L - 2 * T, D - 2 * T)
    .extrude(H)
    .edges("|Z")
    .fillet(R - T)
)

body = outer.cut(cavity)

# ---------------- two internal dividers -> three compartments ----------------
for xc in (-DIV_X, DIV_X):
    div = (
        cq.Workplane("XY")
        .workplane(offset=FLOOR - 1.0)
        .center(xc, 0)
        .rect(DIV_T, D - 2 * T + 2.0)
        .extrude(H)
    )
    body = body.union(div)

# ---------------- scooped / sloped top opening ----------------
scoop = (
    cq.Workplane("YZ")
    .moveTo(-D / 2 - 20.0, FRONT_H)
    .spline([(0.0, 112.0), (D / 2 - T, H)], includeCurrent=True)
    .lineTo(D / 2 + 20.0, H)
    .lineTo(D / 2 + 20.0, H + 45.0)
    .lineTo(-D / 2 - 20.0, H + 45.0)
    .close()
    .extrude(L / 2 + 20.0, both=True)
)
body = body.cut(scoop)

# ---------------- bottom edge chamfer (before holes) ----------------
body = body.faces("<Z").edges().chamfer(1.2)

# ---------------- drain holes in the floor ----------------
pts = [(x, y) for x in (-36.0, 0.0, 36.0) for y in (-24.0, 0.0, 24.0)]
drain = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR - 1.0)
    .pushPoints(pts)
    .circle(3.0)
    .extrude(FLOOR + 2.0)
)
body = body.cut(drain)

result = body