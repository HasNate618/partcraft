import cadquery as cq
from math import tan, radians, sin, cos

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
cone = (cq.Workplane("XY").circle(22).workplane(offset=26).circle(16)
        .loft(ruled=True).translate((0, -26, 10)))

# ---------------- tilted puck disc (48 dia x 12, leaning 40 deg) ----------------
A = radians(40.0)
disc = (cq.Workplane("XY").circle(24).extrude(12).translate((0, 0, -6))
        .rotate((0, 0, 0), (1, 0, 0), 40).translate((0, -26, 44)))

# ---------------- puck recess (29 mm dia x 7 deep) ----------------
recess = (cq.Workplane("XY").circle(14.5).extrude(20).translate((0, 0, -1))
          .rotate((0, 0, 0), (1, 0, 0), 40).translate((0, -26, 44)))

# ---------------- cable notch guiding the puck cable over the rim ----------------
slot = (cq.Workplane("XY").box(28, 9, 9)
        .rotate((0, 0, 0), (1, 0, 0), 40)
        .translate((20, -26 - 2.5 * sin(A), 44 + 2.5 * cos(A))))

# ---------------- phone charging cable tunnel ----------------
tunnel = cq.Workplane("XY").box(14, 70, 8).translate((0, 53, 6))

result = base.union(wall).union(lip).union(cone).union(disc)
result = result.cut(recess).cut(slot).cut(tunnel)

# soften the pedestal / base junction
sel = cq.selectors.BoxSelector((-1, -27, 9.4), (1, -25, 10.6))
result = result.edges(sel).fillet(2)

cq.exporters.export(result, "/tmp/dock.stl")