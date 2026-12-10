import cadquery as cq

L, W, H = 350.0, 70.0, 45.0
t = 2.0
r_out = 30.0

# ---- outer body: 350 x 70 x 45, plan corners rounded R30 (vertical edges) ----
outer = cq.Workplane("XY").rect(L, W).extrude(H).edges("|Z").fillet(r_out)

# ---- inner cavity: 2 mm wall all round, concentric radii keep thickness exact ----
inner = (
    cq.Workplane("XY")
    .workplane(offset=t)
    .rect(L - 2 * t, W - 2 * t)
    .extrude(H)
    .edges("|Z")
    .fillet(r_out - t)
)

tray = outer.cut(inner)

# ---- four 2 mm dividers, 80 mm apart (centred) -> five slots ----
for x in (-120.0, -40.0, 40.0, 120.0):
    d = (
        cq.Workplane("XY")
        .transformed(offset=(x, 0, 0))
        .box(2.0, W - 2 * t + 2.0, H, centered=(True, True, False))
    )
    tray = tray.union(d)

# ---- soften the rim/divider top edges for handling and printing ----
result = tray.edges(cq.selectors.BoxSelector((-176, -36, H - 0.01), (176, 36, H + 0.01))).chamfer(0.5)