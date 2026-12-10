import cadquery as cq

W, D, H = 480.0, 200.0, 75.0
TOP_T, WALL, TOP_R = 6.0, 5.0, 4.0
CAV_R = 50.0

blk = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))
blk = blk.faces(">Z").edges().fillet(TOP_R)
print("block vol", blk.val().Volume(), "bbox", blk.val().BoundingBox().xlen, blk.val().BoundingBox().zlen)

cav_w, cav_d = W - 2 * WALL, D - 2 * WALL
cav_h = H - TOP_T + 1.0
cavity = (
    cq.Workplane("XY")
    .box(cav_w - 2 * CAV_R, cav_d - 2 * CAV_R, cav_h, centered=(True, True, False))
    .translate((0, 0, -1.0))
)
print("cav box vol", cavity.val().Volume(), "area", cavity.val().Volume() / cav_h)
for sx in (-1, 1):
    for sy in (-1, 1):
        corner = (
            cq.Workplane("XY")
            .center(sx * (cav_w / 2 - CAV_R), sy * (cav_d / 2 - CAV_R))
            .circle(CAV_R)
            .extrude(cav_h)
            .translate((0, 0, -1.0))
        )
        print("corner vol", corner.val().Volume())
        cavity = cavity.union(corner)
print("cavity vol", cavity.val().Volume(), "area", cavity.val().Volume() / cav_h)

hollow = blk.cut(cavity)
print("hollow vol", hollow.val().Volume(), "solids", len(hollow.solids().vals()))
print("bbox", hollow.val().BoundingBox().xlen, hollow.val().BoundingBox().ylen, hollow.val().BoundingBox().zlen)

result = hollow