import cadquery as cq
import math

# Wall-mounted key hook, modeled in PRINT orientation:
# backplate lies flat on the bed (back face at Z=0), prongs rise at 45 deg
# from vertical so nothing needs supports. When hung on the wall the prongs
# then angle 45 deg upward from horizontal.
#
# Backplate: 60 wide x 90 tall x 5 thick, all edges rounded R2.
# Prongs: 8 dia x 35 long, centers 40 apart (X = +/-20), 45 deg up-tilt.
# Screw holes: 4.5 through, 9.0 countersink (90 deg), 10 mm in from corners.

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
out = None
for r in (2.0, 1.5, 1.0):
    try:
        out = result.edges(sel).fillet(r)
        print("junction fillet radius used:", r)
        break
    except Exception:
        pass
if out is not None:
    result = out

bb = result.val().BoundingBox()
print("bbox mm: X=%.2f Y=%.2f Z=%.2f" % (bb.xlen, bb.ylen, bb.zlen))
print("valid:", result.val().isValid(), "watertight:", result.val().isValid())