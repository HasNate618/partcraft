import cadquery as cq

W = 100.0      # overall width
H = 50.0       # backplate height
T = 4.0        # plate / wall thickness
REACH = 25.0   # hook forward reach from plate front face
HW = 14.0      # hook width (X)
DEPTH = 15.0   # shelf depth forward from plate front face

# ---------------- backplate (y 0..4, z 0..50) ----------------
plate = (cq.Workplane("XY")
         .box(W, T, H, centered=(False, False, False))
         .translate((-W / 2, 0, 0)))
# round the top corners of the backplate
for sx in (-W / 2, W / 2):
    plate = plate.edges(cq.selectors.BoxSelector((sx - 1, -1, H - 1), (sx + 1, T + 1, H + 1))).fillet(8.0)
result = plate

# ---------------- three forward hooks on the bottom edge ----------------
# profile in Y-Z: horizontal arm + upturned finger at the front
hook_pts = [(0, 0), (T + REACH, 0), (T + REACH, 16), (T + REACH - 4, 16), (T + REACH - 4, 8), (0, 8)]
for cx in (-30.0, 0.0, 30.0):
    hook = (cq.Workplane("YZ")
            .polyline(hook_pts).close()
            .extrude(HW)
            .translate((cx - HW / 2, 0, 0)))
    # soften the finger tip and the inside corner where finger meets arm
    hook = hook.edges(cq.selectors.BoxSelector(
        (cx - HW / 2 - 1, T + REACH - 0.6, 15.4), (cx + HW / 2 + 1, T + REACH + 0.6, 16.6))).fillet(1.5)
    hook = hook.edges(cq.selectors.BoxSelector(
        (cx - HW / 2 - 1, T + REACH - 4.6, 7.6), (cx + HW / 2 + 1, T + REACH - 3.4, 8.6))).fillet(1.5)
    result = result.union(hook)

# ---------------- shelf (tray floor) above the hooks ----------------
shelf_bot = 22.0
shelf = (cq.Workplane("XY")
         .box(W, DEPTH, T, centered=(False, False, False))
         .translate((-W / 2, 0, shelf_bot)))
result = result.union(shelf)

# front retaining lip of the tray
lip = (cq.Workplane("XY")
       .box(W, T, 8, centered=(False, False, False))
       .translate((-W / 2, DEPTH - T, shelf_bot + T)))
result = result.union(lip)

# tray side walls
for sx in (-W / 2, W / 2 - T):
    side = (cq.Workplane("XY")
            .box(T, DEPTH, 8, centered=(False, False, False))
            .translate((sx, 0, shelf_bot + T)))
    result = result.union(side)

# ---------------- two 4 mm mounting holes ----------------
for cx in (-38.0, 38.0):
    hole = cq.Solid.makeCylinder(2.0, 12.0, cq.Vector(cx, -4, 42), cq.Vector(0, 1, 0))
    result = result.cut(cq.Workplane(obj=hole))

result = result.clean()

bb = result.val().BoundingBox()
print("bbox", bb.xlen, bb.ylen, bb.zlen)
print("solids", len(result.solids().vals()))