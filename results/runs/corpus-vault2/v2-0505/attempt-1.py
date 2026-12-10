import cadquery as cq
from math import tan, radians

TILT = 20.0
t = tan(radians(TILT))

# ---------------- base plate ----------------
base = cq.Workplane("XY").box(150, 100, 10).translate((0, 0, 5))
base = base.edges("|Z").fillet(15)

# ---------------- phone back wall (leaning 20 deg) ----------------
wall = (cq.Workplane("YZ")
        .polyline([(22, 10), (22 + 48 * t, 58), (50, 58), (50, 10)])
        .close()
        .extrude(50, both=True))

# ---------------- phone front lip (same lean, 13 mm slot between) ----------------
lip = (cq.Workplane("YZ")
       .polyline([(-0.35, 10), (-0.35 + 22 * t, 32), (16.17, 32), (8.16, 10)])
       .close()
       .extrude(50, both=True))

# ---------------- watch pedestal (cone) ----------------
cone = (cq.Workplane("XY").circle(22).workplane(offset=30).circle(16)
        .loft(ruled=True).translate((0, -26, 10)))

# ---------------- tilted puck disc ----------------
disc = (cq.Workplane("XY").circle(24).extrude(10).translate((0, 0, -5))
        .rotate((0, 0, 0), (1, 0, 0), 45).translate((0, -26, 44)))

# ---------------- puck recess (29 mm dia x 7 deep) ----------------
recess = (cq.Workplane("XY").circle(14.5).extrude(20).translate((0, 0, -7))
          .rotate((0, 0, 0), (1, 0, 0), 45).translate((0, -26, 44)))

# ---------------- cable slot through disc rim ----------------
slot = (cq.Workplane("XY").box(32, 12, 12)
        .rotate((0, 0, 0), (1, 0, 0), 45)
        .translate((0, -26 + 21 * 0.7071, 44 + 21 * 0.7071)))

# ---------------- phone charging cable tunnel ----------------
tunnel = cq.Workplane("XY").box(14, 70, 8).translate((0, 53, 6))

result = base.union(wall).union(lip).union(cone).union(disc)
result = result.cut(recess).cut(slot).cut(tunnel)

cq.exporters.export(result, "/tmp/dock.stl")