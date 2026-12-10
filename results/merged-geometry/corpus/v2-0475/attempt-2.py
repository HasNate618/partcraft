import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 90.0, 60.0, 50.0          # overall envelope
WALL = 5.0                          # side / wall thickness
BASE = 8.0                          # material under each well floor
HOLE_D, HOLE_DEPTH = 28.0, 35.0     # brush wells
CORNER_R, TOP_R = 12.0, 3.0         # rounded corners / top edge round
SLOT_W, SLOT_L = 10.0, 20.0         # drainage slot width / length
NOTCH_W, NOTCH_H = 20.0, 12.0       # rear cable notch

HOLE_R = HOLE_D / 2.0                        # 14
HOLE_CX = W / 2 - WALL - HOLE_R              # 26  -> 5 mm wall to the sides
FLOOR_Z = H - HOLE_DEPTH                     # 15  well floor height
POCKET_Z = FLOOR_Z - BASE                    # 7   underside relief -> 8 mm base
POCKET_INSET = WALL                          # 5
POCKET_R = CORNER_R - POCKET_INSET           # 7


def slab(cx, cy, z0, sx, sy, sz):
    """Box cutter in global coords, centred in X/Y, starting at z0."""
    return (cq.Workplane("XY", origin=(cx, cy, z0))
            .box(sx, sy, sz, centered=(True, True, False)))


# ---------------- body ----------------
result = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))
result = result.edges("|Z").fillet(CORNER_R)          # rounded plan corners
result = result.faces(">Z").edges().fillet(TOP_R)     # softened top rim

# ---------------- two brush wells: 28 dia x 35 deep ----------------
for cx in (-HOLE_CX, HOLE_CX):
    result = result.cut(
        cq.Workplane("XY", origin=(cx, 0, FLOOR_Z))
        .circle(HOLE_R)
        .extrude(H - FLOOR_Z + 1.0)
    )

# ---------------- underside relief: leaves an 8 mm base under the wells ----
pocket = (cq.Workplane("XY", origin=(0, 0, -1))
          .box(W - 2 * POCKET_INSET, D - 2 * POCKET_INSET, POCKET_Z + 1.0,
               centered=(True, True, False))
          .edges("|Z").fillet(POCKET_R))
result = result.cut(pocket)

# ---------------- 10 mm drainage slot through each well floor -------------
for cx in (-HOLE_CX, HOLE_CX):
    result = result.cut(
        slab(cx, 0, POCKET_Z - 1.0, SLOT_W, SLOT_L, (FLOOR_Z - POCKET_Z) + 2.0)
    )

# ---------------- 20 mm cable notch through the rear wall ----------------
result = result.cut(slab(0, D / 2 - WALL / 2.0, 0.0, NOTCH_W, WALL + 2.0, NOTCH_H))

result = result.clean()

bb = result.val().BoundingBox()
print("bbox", bb.xlen, bb.ylen, bb.zlen)
print("solids", len(result.solids().vals()))
print("volume", result.val().Volume())