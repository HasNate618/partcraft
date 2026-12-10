import cadquery as cq

# DIAGNOSTIC: identical construction, scaled down to fit the 250x210x210 bed
W, D, H = 240.0, 200.0, 80.0
T, t = 12.0, 4.0
ch = 15.0

part = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))

inner_w = W - 2 * t
inner_h = H - T
pts = [
    (-inner_w / 2, -1.0),
    (inner_w / 2, -1.0),
    (inner_w / 2, inner_h - ch),
    (inner_w / 2 - ch, inner_h),
    (-inner_w / 2 + ch, inner_h),
    (-inner_w / 2, inner_h - ch),
]
cavity = cq.Workplane("XZ").polyline(pts).close().extrude(D / 2 + 1.0, both=True)
part = part.cut(cavity)

part = (
    part.edges("|Z")
    .filter(lambda e: abs(abs(e.Center().x) - W / 2) < 1e-6
            and abs(abs(e.Center().y) - D / 2) < 1e-6)
    .fillet(6.0)
)
part = part.faces(">Z").edges().chamfer(1.5)
part = part.faces("<Z").edges().chamfer(1.0)

result = part