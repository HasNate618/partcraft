import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BORE_R = 2.95                 # 5.9 mm bore -> grips 5-6 mm cables
WALL   = 2.2
OUT_R  = BORE_R + WALL        # 5.15
DEPTH  = 10.0                 # length along the cable (Y)
ZC     = 6.9                  # ring axis height above the bed
ALPHA  = 57.0                 # half angle of mouth from vertical -> 4.95 mm mouth

BASE_L, BASE_W, BASE_T = 24.0, 14.0, 3.0
HOLE_X, HOLE_D, CSK_D  = 8.5, 3.4, 6.2

# ---------------- base plate with 2 countersunk screw holes ----------------
base = (cq.Workplane("XY")
        .box(BASE_L, BASE_W, BASE_T, centered=(True, True, False))
        .edges("|Z").fillet(3.0))
base = (base.faces(">Z").workplane()
        .pushPoints([(-HOLE_X, 0.0), (HOLE_X, 0.0)])
        .cskHole(HOLE_D, CSK_D, 90))

# ---------------- C-clip ring (axis along Y = cable direction) ----------------
outer = cq.Workplane("XZ").circle(OUT_R).extrude(DEPTH / 2.0, both=True).translate((0, 0, ZC))
inner = cq.Workplane("XZ").circle(BORE_R).extrude(DEPTH / 2.0, both=True).translate((0, 0, ZC))
ring = outer.cut(inner)

# open the top with a wedge -> snap mouth narrower than the bore
t = math.tan(math.radians(ALPHA))
wedge = (cq.Workplane("XZ")
         .polyline([(0.0, ZC), (25.0 * t, ZC + 25.0), (-25.0 * t, ZC + 25.0)])
         .close()
         .extrude(20.0, both=True))
ring = ring.cut(wedge)

# round the two lip tips so the cable slides in
ring = ring.edges("|Y").fillet(0.9)

# ---------------- assemble ----------------
result = base.union(ring)