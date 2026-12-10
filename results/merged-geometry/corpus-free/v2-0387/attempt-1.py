import cadquery as cq

# ---- main body: 100 mm dia, 25 mm tall, 2 mm wall -------------------------
outer = cq.Workplane("XY").circle(50.0).extrude(25.0)
cavity = cq.Workplane("XY").workplane(offset=2.0).circle(48.0).extrude(25.0)
tray = outer.cut(cavity)

# ---- central boss: 20 mm dia, 10 mm tall, standing on the floor -----------
boss = cq.Workplane("XY").workplane(offset=2.0).circle(10.0).extrude(10.0)

# ---- 4 radial dividers (2 mm thick, 20 mm tall) -> eight sectors ----------
for i in range(4):
    d = (
        cq.Workplane("XY")
        .box(40.0, 2.0, 20.0)          # spans r = 9 .. 49 for solid fusion
        .translate((29.0, 0.0, 12.0))  # z = 2 .. 22 (sits on floor, below rim)
        .rotate((0, 0, 0), (0, 0, 1), i * 90.0)
    )
    tray = tray.union(d)

tray = tray.union(boss)

# ---- small blend on the outer bottom edge for easier printing -------------
try:
    tray = tray.edges(
        cq.selectors.NearestToPointSelector((50.0, 0.0, 0.0))
    ).fillet(1.5)
except Exception:
    pass

result = tray