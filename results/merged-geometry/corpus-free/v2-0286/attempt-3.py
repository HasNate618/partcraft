import cadquery as cq

# ---- parameters (mm) ----
W = 80.0          # outer footprint
H = 75.0          # overall height
WALL = 3.0        # side wall thickness
FLOOR = 4.0       # base thickness
R_OUT = 6.0       # outer vertical corner radius
LIP_T = 6.0       # rim lip thickness (inward thickening)
LIP_H = 6.0       # rim lip height (band depth)

# ---- outer body ----
outer = (
    cq.Workplane("XY")
    .rect(W, W)
    .extrude(H)
    .edges("|Z")
    .fillet(R_OUT)
)

# ---- main cavity (3 mm walls, 4 mm floor), stops 6 mm below the rim ----
pocket = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(W - 2 * WALL, W - 2 * WALL)
    .extrude(H - FLOOR - LIP_H)
    .edges("|Z")
    .fillet(R_OUT - WALL)
)

# ---- top 6 mm band: narrower cut leaves a 6 mm thick rim lip ----
rim = (
    cq.Workplane("XY")
    .workplane(offset=H - LIP_H)
    .rect(W - 2 * LIP_T, W - 2 * LIP_T)
    .extrude(LIP_H + 1.0)
    .edges("|Z")
    .fillet(2.0)
)

body = outer.cut(pocket).cut(rim)

# ---- three 5 mm drain holes in the base ----
drains = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints([(-25.0, 0.0), (0.0, 0.0), (25.0, 0.0)])
    .circle(2.5)
    .extrude(FLOOR + 2.0)
)

result = body.cut(drains)