import cadquery as cq
import math

W, H, T = 60.0, 90.0, 5.0
PRONG_D, PRONG_L = 8.0, 35.0
PRONG_SPACING = 40.0
PRONG_Y = -10.0
HOLE_D, CSK_D, CSK_ANG = 4.5, 9.0, 90.0
HOLE_X, HOLE_Y = 20.0, 35.0
FIL = 2.0

plate = cq.Workplane("XY").box(W, H, T, centered=(True, True, False))
plate = plate.edges().fillet(FIL)
plate = (
    plate.faces(">Z").workplane()
    .pushPoints([(HOLE_X, HOLE_Y), (-HOLE_X, HOLE_Y),
                 (HOLE_X, -HOLE_Y), (-HOLE_X, -HOLE_Y)])
    .cskHole(HOLE_D, CSK_D, CSK_ANG)
)

def make_prong():
    p = cq.Workplane("XY").circle(PRONG_D / 2).extrude(PRONG_L + 1.4)
    p = p.edges(">Z").fillet(FIL)
    p = p.rotate((0, 0, 0), (1, 0, 0), 45)
    return p

prong_r = make_prong().translate(( PRONG_SPACING / 2, PRONG_Y, T - 1.0))
prong_l = make_prong().translate((-PRONG_SPACING / 2, PRONG_Y, T - 1.0))

result = plate.union(prong_r).union(prong_l)

sel = cq.selectors.BoxSelector((-27, PRONG_Y - 7, T - 0.1), (27, PRONG_Y + 7, T + 0.1))
edges = result.edges(sel).vals()
print("num junction edges:", len(edges))
for e in edges:
    c = e.Center()
    print("  edge center:", round(c.x,2), round(c.y,2), round(c.z,2), "len", round(e.Length(),2), "type", e.geomType())

for r in (2.0, 1.5, 1.0):
    try:
        out = result.edges(sel).fillet(r)
        print("fillet OK at r =", r, "valid:", out.val().isValid())
        break
    except Exception as ex:
        print("fillet failed at r =", r, ex)

result = out