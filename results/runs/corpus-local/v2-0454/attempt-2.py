import cadquery as cq

# ---- overall envelope -------------------------------------------------
W, D, H = 400.0, 250.0, 80.0      # width (X), depth (Y), height (Z)
PLATE_T = 5.0                      # top plate thickness
WALL_T  = 25.0                     # solid side wall thickness
CUB_W, CUB_H = 60.0, 40.0          # cubby opening width / height
DIV_T   = 6.0                      # vertical divider thickness
END_T   = 18.0                     # storage block end wall thickness
R       = 3.0                      # edge fillet radius

# ---- shell: top plate + two solid side walls --------------------------
body = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))

cavity = (
    cq.Workplane("XY")
    .box(W - 2 * WALL_T, D + 40.0, H - PLATE_T + 2.0, centered=(True, True, False))
    .translate((0, 0, -1.0))       # z = -1 .. 75  (leaves 5 mm plate on top)
)
body = body.cut(cavity)

# ---- central storage block with three cubbies -------------------------
block_w = 3 * CUB_W + 2 * DIV_T + 2 * END_T          # 228 mm
block = (
    cq.Workplane("XY")
    .box(block_w, D, H - PLATE_T + 1.0, centered=(True, True, False))  # z 0..76
)
body = body.union(block)

# cubby tunnels, open front and back (-Y / +Y)
pitch = CUB_W + DIV_T                                 # 66 mm
for cx in (-pitch, 0.0, pitch):
    cut = (
        cq.Workplane("XY")
        .box(CUB_W, D + 40.0, CUB_H + 1.0, centered=(True, True, False))
        .translate((cx, 0, -1.0))                     # z -1 .. 40
    )
    body = body.cut(cut)

# ---- 3 mm fillets: vertical edges + top plate perimeter ---------------
top_edges = body.faces(">Z").edges().vals()

vert = []
for e in body.edges("|Z").vals():
    c = e.Center()
    ax = abs(c.x)
    # skip the two vertical edges each side of a 6 mm divider (full-round risk)
    if abs(ax - 30.0) < 1.0 or abs(ax - 36.0) < 1.0:
        continue
    vert.append(e)

result = body.val().fillet(R, top_edges + vert)