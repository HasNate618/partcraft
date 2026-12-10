import cadquery as cq
import math

s45 = math.sin(math.radians(45.0))

SLEEVE_OD   = 33.0      # 25 mm tube + 2 x 4 mm wall
BORE        = 25.0
SLEEVE_L    = 40.0      # length along the tube axis
PLATE_L     = 30.0      # flat mounting tab length
PLATE_W     = 33.0
PLATE_T     = 6.0
SADDLE      = 6.0       # extension of the base under the sleeve foot
HOLE_D      = 4.0
HOLE_SPACING= 20.0
FLOOR_T     = 18.0      # pocket floor position along the axis

# mitered foot half-length in X at the bed plane
foot_half = (SLEEVE_OD / 2.0) / s45          # 23.334
xc = foot_half                                # sleeve foot starts at x = 0

# ---------------- sleeve (45 deg) ----------------
outer = (cq.Workplane("XY")
         .box(SLEEVE_OD, SLEEVE_OD, SLEEVE_L + 20.0, centered=(True, True, False))
         .translate((0, 0, -20.0)))           # local z: -20 .. 40
bore = (cq.Workplane("XY")
        .box(BORE, BORE, 30.0, centered=(True, True, False))
        .translate((0, 0, FLOOR_T)))          # local z: 18 .. 48 (blind socket)

sleeve = outer.cut(bore)
sleeve = sleeve.rotate((0, 0, 0), (0, 1, 0), 45).translate((xc, 0, 0))

# trim everything below the print bed / mounting plane
below = (cq.Workplane("XY")
         .box(400, 400, 200, centered=(True, True, False))
         .translate((0, 0, -200.0)))
sleeve = sleeve.cut(below)

# ---------------- flat mounting tab ----------------
plate = (cq.Workplane("XY")
         .box(PLATE_L + SADDLE, PLATE_W, PLATE_T, centered=(False, True, False))
         .translate((-PLATE_L, 0, 0)))        # x: -30 .. +6, z: 0 .. 6
# round the two free corners of the tab
plate = plate.edges(cq.selectors.BoxSelector((-31.0, -17.0, -1.0),
                                             (-29.0, 17.0, 7.0))).fillet(5.0)

body = plate.union(sleeve)

# ---------------- two 4 mm holes, 20 mm apart ----------------
holes = (cq.Workplane("XY").workplane(offset=-1.0)
         .pushPoints([(-25.0, 0.0), (-5.0, 0.0)])
         .circle(HOLE_D / 2.0).extrude(PLATE_T + 2.0))
body = body.cut(holes)

result = body