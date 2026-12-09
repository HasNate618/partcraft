import cadquery as cq
from cadquery import Vector

L, W, H = 200.0, 80.0, 90.0          # overall envelope (mm)
wall = 2.0                            # wall thickness
base_t = 5.0                          # base plate (flat printing face)
shelf_t = 5.0                         # shelf thickness
lip_h = 15.0                          # front lip height
hole_d = 22.0
hole_r = hole_d / 2.0
n_holes = 8


def blk(x0, y0, z0, dx, dy, dz):
    return cq.Solid.makeBox(dx, dy, dz, Vector(x0, y0, z0))


# --- structure ---------------------------------------------------------
solids = [
    blk(0, 0, 0, L, W, base_t),                 # flat base
    blk(0, 0, 0, wall, W, H),                   # left wall
    blk(L - wall, 0, 0, wall, W, H),            # right wall
    blk(0, W - wall, 0, L, wall, H),            # back wall
    blk(0, 0, 0, L, wall, lip_h),               # front lip (15 mm)
]

shelf_zs = [40.0, H - shelf_t]                  # two tiers
for z in shelf_zs:
    solids.append(blk(wall, wall, z, L - 2 * wall, W - 2 * wall, shelf_t))

part = solids[0]
for s in solids[1:]:
    part = part.fuse(s)
part = part.clean()

# --- 2 x 8 bottle holes ------------------------------------------------
margin = 3.0                                     # side margin to hole edge
pitch = (L - 2 * wall - 2 * margin - hole_d) / (n_holes - 1)   # = 24.0
x0 = wall + margin + hole_r
yc = W / 2.0

cutters = []
for z in shelf_zs:
    for i in range(n_holes):
        x = x0 + i * pitch
        cutters.append(
            cq.Solid.makeCylinder(hole_r, shelf_t + 2.0,
                                  Vector(x, yc, z - 1.0), Vector(0, 0, 1))
        )

cut = cutters[0]
for c in cutters[1:]:
    cut = cut.fuse(c)
part = part.cut(cut).clean()

result = cq.Workplane("XY").newObject([part])