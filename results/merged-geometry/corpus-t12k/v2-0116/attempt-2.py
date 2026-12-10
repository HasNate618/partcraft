import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 189.6   # overall width  (3 bays)
D        = 78.0    # overall depth
H_BACK   = 90.0    # back wall height
H_FRONT  = 40.0    # front wall height
T        = 2.4     # wall thickness
F_       = 2.0     # floor thickness
R_OUT    = 5.0     # outer vertical corner radius
R_IN     = R_OUT - T      # 2.6 -> keeps a constant 2.4 wall at corners
DIV_T    = 2.4     # divider thickness
DIV_DROP = 3.0     # dividers sit this far below the rim
BAYS     = 3

y0, y1 = -D/2, D/2

def rimz(y):
    """height of the sloped rim at depth y"""
    return H_FRONT + (H_BACK - H_FRONT) * (y - y0) / D

# ---------------- outer shell ----------------
body = (
    cq.Workplane("XY")
    .rect(W, D)
    .extrude(H_BACK)
    .edges("|Z")
    .fillet(R_OUT)
)

# ---------------- sloped rim (low at front, tall at back) ----------------
slope_pts = [
    (y0 - 25, rimz(y0 - 25)),
    (y1 + 25, rimz(y1 + 25)),
    (y1 + 25, H_BACK + 50),
    (y0 - 25, H_BACK + 50),
]
slope_tool = (
    cq.Workplane("YZ", origin=(-W/2 - 20, 0, 0))
    .polyline(slope_pts)
    .close()
    .extrude(W + 40)
)
body = body.cut(slope_tool)

# ---------------- hollow it out (constant 2.4 wall, rounded inner corners) ----------------
pocket = (
    cq.Workplane("XY", origin=(0, 0, F_))
    .rect(W - 2*T, D - 2*T)
    .extrude(200)
    .edges("|Z")
    .fillet(R_IN)
)
body = body.cut(pocket)

# ---------------- dividers ----------------
inner_w = W - 2*T
bay     = (inner_w - (BAYS - 1)*DIV_T) / BAYS

def divider(x):
    pts = [
        (y0 + 0.5, F_ - 1.0),
        (y1 - 0.5, F_ - 1.0),
        (y1 - 0.5, rimz(y1 - 0.5) - DIV_DROP),
        (y0 + 0.5, rimz(y0 + 0.5) - DIV_DROP),
    ]
    return (
        cq.Workplane("YZ", origin=(x, 0, 0))
        .polyline(pts)
        .close()
        .extrude(DIV_T)
    )

div_x = [-inner_w/2 + bay + i*(bay + DIV_T) for i in range(BAYS - 1)]

result = body
for x in div_x:
    result = result.union(divider(x))

result = result.clean()

# tiny chamfer on the bed-contact edge to fight elephant's foot
try:
    result = result.faces("<Z").edges().chamfer(0.6)
except Exception:
    pass