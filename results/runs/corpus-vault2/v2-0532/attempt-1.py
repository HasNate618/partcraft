import cadquery as cq

W, D, H = 500.0, 220.0, 80.0   # overall envelope (X, Y, Z)
T, t = 12.0, 4.0               # top platform thickness, side wall thickness
ch = 12.0                      # 45 deg relief where walls meet platform underside

# ---- outer block ----
part = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))

# ---- inner cavity: through from front to back, open at both ends ----
inner_w = W - 2 * t            # 492 clear span
inner_h = H - T                # 68 clear height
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

# ---- soften the four outer vertical corners ----
part = (
    part.edges("|Z")
    .filter(lambda e: abs(abs(e.Center().x) - W / 2) < 1e-6
            and abs(abs(e.Center().y) - D / 2) < 1e-6)
    .fillet(6.0)
)

# ---- edge chamfers (top for looks, bottom for elephant-foot relief) ----
part = part.faces(">Z").edges().chamfer(1.5)
part = part.faces("<Z").edges().chamfer(1.0)

result = part