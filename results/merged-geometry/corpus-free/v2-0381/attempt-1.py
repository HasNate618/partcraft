import cadquery as cq

L, W, H = 350.0, 70.0, 45.0
t = 2.0
r_out = 30.0

# Outer shell: rounded-plan tray body (R30 vertical corner edges)
outer = cq.Workplane("XY").rect(L, W).extrude(H).edges("|Z").fillet(r_out)

# Inner cavity: offset walls 2 mm, concentric corner radii so wall is uniform
inner = (
    cq.Workplane("XY")
    .workplane(offset=t)
    .rect(L - 2 * t, W - 2 * t)
    .extrude(H)
    .edges("|Z")
    .fillet(r_out - t)
)

tray = outer.cut(inner)

# Four 2 mm dividers, 80 mm apart, centred -> five slots
div_x = [-120.0, -40.0, 40.0, 120.0]
for x in div_x:
    d = (
        cq.Workplane("XY")
        .transformed(offset=(x, 0, 0))
        .box(2.0, W - 2 * t + 2.0, H, centered=(True, True, False))
    )
    tray = tray.union(d)

result = tray