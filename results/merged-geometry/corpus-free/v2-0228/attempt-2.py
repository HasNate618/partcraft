import cadquery as cq
import math

OD = 90.0
R = OD / 2.0
H = 110.0
WALL = 3.0
FLOOR = 6.0
LID = 6.0

# --- body: solid cylinder with softened base and rim ---
body = (
    cq.Workplane("XY")
    .circle(R)
    .extrude(H)
    .faces("<Z").edges().fillet(4.0)
    .faces(">Z").edges().fillet(2.0)
)

# --- hollow the inside, leaving a floor and a thick top plate ---
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .circle(R - WALL)
    .extrude(H - LID - FLOOR)
)
body = body.cut(cavity)

# --- brush hole pattern: (x, y, diameter) ---
holes = [(0.0, 0.0, 18.0)]                     # 1 big powder brush
for i in range(6):                              # 6 medium brushes
    a = math.radians(15.0 + i * 60.0)
    holes.append((22.0 * math.cos(a), 22.0 * math.sin(a), 10.0))
for i in range(10):                             # 10 slim brushes / liners
    a = math.radians(i * 36.0)
    holes.append((36.0 * math.cos(a), 36.0 * math.sin(a), 7.0))

cutter = None
for x, y, d in holes:
    c = (
        cq.Workplane("XY")
        .workplane(offset=H - LID - 2.0)
        .center(x, y)
        .circle(d / 2.0)
        .extrude(LID + 5.0)
    )
    cutter = c if cutter is None else cutter.union(c)

body = body.cut(cutter)

# --- countersunk lead-in (45deg, 0.8mm deep) on every hole entry ---
lead = None
for x, y, d in holes:
    cone = cq.Workplane("XY").add(
        cq.Solid.makeCone(
            d / 2.0, d / 2.0 + 1.8, 1.8,
            cq.Vector(x, y, H - 0.8),
            cq.Vector(0, 0, 1),
        )
    )
    lead = cone if lead is None else lead.union(cone)

body = body.cut(lead)

result = body