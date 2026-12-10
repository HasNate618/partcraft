import cadquery as cq

# Monitor riser: 500 W x 220 D x 80 H, 12 mm top platform, 4 mm side walls,
# open front and back, printed platform-up (inverted U).
W, D, H = 500.0, 220.0, 80.0
T, t = 12.0, 4.0     # platform thickness, side wall thickness
ch = 15.0           # 45 deg self-supporting relief under the platform

# ---- outer block ----
part = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))

# ---- inner cavity: through front-to-back, open both ends, chamfered top corners ----
inner_w = W - 2 * t          # 492 clear span between the walls
inner_h = H - T              # 68 clear height under the platform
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

# ---- edge chamfers: 1.5 mm on top face, 1.0 mm elephant-foot relief at the base ----
part = part.faces(">Z").edges().chamfer(1.5)
part = part.faces("<Z").edges().chamfer(1.0)

result = part