import cadquery as cq

# ---- nominal envelope -------------------------------------------------
L = 160.0        # overall length  (X)
W = 90.0         # overall width   (Y)
H = 25.0         # overall height  (Z)
t = 1.5          # floor / wall / partition thickness
R = 4.0          # outside corner radius
Ri = R - t       # inside corner radius (2.5)

cols, rows = 3, 2

inner_w = L - 2 * t            # 157.0
inner_d = W - 2 * t            # 87.0
cell_w = (inner_w - (cols - 1) * t) / cols    # ~51.33
cell_d = (inner_d - (rows - 1) * t) / rows    # 42.75

# ---- outer shell ------------------------------------------------------
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z").fillet(R)
)

pocket = (
    cq.Workplane("XY")
    .box(inner_w, inner_d, H + 2.0, centered=(True, True, False))
    .translate((0, 0, t))
    .edges("|Z").fillet(Ri)
)

tray = outer.cut(pocket)

# ---- 1.5 mm partitions, flush with the rim ---------------------------
def xpart(xc):
    return (
        cq.Workplane("XY")
        .box(t, inner_d + 0.4, H - t + 0.2, centered=(True, True, False))
        .translate((xc, 0, t - 0.2))
    )

def ypart(yc):
    return (
        cq.Workplane("XY")
        .box(inner_w + 0.4, t, H - t + 0.2, centered=(True, True, False))
        .translate((0, yc, t - 0.2))
    )

for i in range(1, cols):
    xc = -inner_w / 2 + i * cell_w + (i - 0.5) * t
    tray = tray.union(xpart(xc))

for j in range(1, rows):
    yc = -inner_d / 2 + j * cell_d + (j - 0.5) * t
    tray = tray.union(ypart(yc))

# soften rim / partition tops for comfortable scooping
result = tray.faces(">Z").edges().chamfer(0.4)