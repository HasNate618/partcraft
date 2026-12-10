import cadquery as cq

L = 340.0
W = 158.0
BASE_T = 6.0
TROUGH_L = 310.0
X0 = (L - TROUGH_L) / 2.0
INNER_R = 28.0
OUTER_R = 34.0
CZ = 36.0
TOP_Z = 26.0
RAIL_Y = 42.5
END_T = 5.0
END_H = 16.0

base = cq.Workplane("XY").rect(L, W).extrude(BASE_T).edges("|Z").fillet(12.0)

def trough(y_off):
    outer = cq.Workplane("YZ").moveTo(0, CZ).circle(OUTER_R).extrude(TROUGH_L)
    inner = cq.Workplane("YZ").moveTo(0, CZ).circle(INNER_R).extrude(TROUGH_L)
    tube = outer.cut(inner)
    cutter = cq.Workplane("XY").box(1200, 1200, 400).translate((0, 0, TOP_Z + 200))
    tube = tube.cut(cutter)
    return tube.translate((X0, y_off, 0))

def bb(o, tag):
    b = o.val().BoundingBox()
    print(tag, round(b.xmin,2), round(b.xmax,2), round(b.ymin,2), round(b.ymax,2), round(b.zmin,2), round(b.zmax,2))

bb(base, "base")
t1 = trough(RAIL_Y)
bb(t1, "t1")
part = base.union(t1)
bb(part, "union1")
t2 = trough(-RAIL_Y)
bb(t2, "t2")
part = part.union(t2)
bb(part, "union2")

result = part