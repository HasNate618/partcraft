import cadquery as cq

L, W, H = 180.0, 90.0, 50.0
WALL = 2.0
FLOOR = 2.0
PART = 2.0
RC = 5.0
NX, NY = 3, 2          # 3 compartments along length, 2 across width

# ---- open-top shell: 2 mm walls, 2 mm floor, R5 vertical corners ----
body = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, True))
    .edges("|Z")
    .fillet(RC)
    .faces(">Z")
    .shell(-WALL)
)

def slab(x0, x1, y0, y1, z0, z1):
    return (
        cq.Workplane("XY")
        .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
        .translate((x0, y0, z0))
    )

ix0, iy0 = -L / 2 + WALL, -W / 2 + WALL
ix1, iy1 = L / 2 - WALL, W / 2 - WALL
cw = ((ix1 - ix0) - (NX - 1) * PART) / NX     # length-wise compartment
ch = ((iy1 - iy0) - (NY - 1) * PART) / NY     # width-wise compartment
z0, z1 = -H / 2 + FLOOR, H / 2                # floor top -> rim
ov = 1.0                                       # embed into walls for a clean union

parts = []
for i in range(1, NX):                         # transverse partitions (run in Y)
    xs = ix0 + i * cw + (i - 1) * PART
    parts.append(slab(xs, xs + PART, iy0 - ov, iy1 + ov, z0, z1))
for j in range(1, NY):                         # longitudinal partition (runs in X)
    ys = iy0 + j * ch + (j - 1) * PART
    parts.append(slab(ix0 - ov, ix1 + ov, ys, ys + PART, z0, z1))

result = body
for p in parts:
    result = result.union(p)

result = result.clean()

# --- sanity check: report compartment sizes and count ---
print("cell length (X):", round(cw, 3), "mm")
print("cell width  (Y):", round(ch, 3), "mm")
print("cell depth  (Z):", round(H - FLOOR, 3), "mm")
print("cells:", NX * NY, "open top at z =", H / 2)
bb = result.val().BoundingBox()
print("bbox:", round(bb.xlen, 3), round(bb.ylen, 3), round(bb.zlen, 3))