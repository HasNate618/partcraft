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

W, H, T = 60.0, 90.0, 5.0          # plate width, height, thickness
PRONG_D, PRONG_L = 8.0, 35.0       # prong diameter, exposed length
PRONG_SPACING = 40.0               # center-to-center
PRONG_Y = -10.0                    # prong row, below mid-height (lower third when hung)
HOLE_D, CSK_D, CSK_ANG = 4.5, 9.0, 90.0
HOLE_X, HOLE_Y = 20.0, 35.0        # hole centers, 10 mm in from edges
FIL = 2.0                          # global edge round

# --- backplate with all outer edges rounded ---
plate = cq.Workplane("XY").box(W, H, T, centered=(True, True, False))
plate = plate.edges().fillet(FIL)

# --- four countersunk screw holes ---
plate = (
    plate.faces(">Z").workplane()
    .pushPoints([(HOLE_X, HOLE_Y), (-HOLE_X, HOLE_Y),
                 (HOLE_X, -HOLE_Y), (-HOLE_X, -HOLE_Y)])
    .cskHole(HOLE_D, CSK_D, CSK_ANG)
)

# --- prong: cylinder with rounded tip, tilted 45 deg, base embedded in plate ---
def make_prong():
    p = cq.Workplane("XY").circle(PRONG_D / 2).extrude(PRONG_L + 1.4)  # +1.4 axial embed
    p = p.edges(">Z").fillet(FIL)                                       # round tip rim
    p = p.rotate((0, 0, 0), (1, 0, 0), 45)                              # tilt: Z -> (0,-sin45,cos45)
    return p

prong_r = make_prong().translate(( PRONG_SPACING / 2, PRONG_Y, T - 1.0))
prong_l = make_prong().translate((-PRONG_SPACING / 2, PRONG_Y, T - 1.0))

result = plate.union(prong_r).union(prong_l)

# --- fillet the prong-to-plate junctions (edges lying on the Z=5 face near prongs) ---
result = result.edges(
    cq.selectors.BoxSelector((-27, PRONG_Y - 7, T - 0.1), (27, PRONG_Y + 7, T + 0.1))
).fillet(FIL)

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)