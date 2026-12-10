import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BAR_D     = 15.0                              # towel-bar diameter it must fit
BORE_R    = 7.7                               # clamp bore radius (0.2 mm clearance per side)
WALL      = 3.0                               # wall thickness
OUT_R     = BORE_R + WALL                     # 10.7 -> 21.4 mm OD (20 mm class C-clamp)
WIDTH     = 25.0                              # clip width, measured along the bar
TOTAL_L   = 70.0                              # overall length (clamp body + lever)
LEVER_L   = 40.0                              # lever length
BODY_H    = TOTAL_L - LEVER_L                 # 30.0  clamp body height
TOP_Z     = OUT_R                             # +10.7 clamp top
BODY_BOT  = TOP_Z - BODY_H                    # -19.3 clamp body bottom
LEVER_END = BODY_BOT - LEVER_L                # -59.3 lever tip
GAP       = 13.5                              # mouth opening between the inner jaw corners
HALF      = math.asin((GAP / 2.0) / BORE_R)   # 61.3 deg half angle of the mouth
LEV_YIN   = -GAP / 2.0                        # -6.75 inner face of tail / lever
LEV_YOUT  = LEV_YIN - WALL                    # -9.75 outer face of tail / lever
CUT_Z     = -math.sqrt(BORE_R**2 - (GAP / 2.0)**2)   # -3.70 mouth corner level

# ---------------- C-clamp ring ----------------
ring = cq.Workplane("YZ").circle(OUT_R).circle(BORE_R).extrude(WIDTH)

# open the mouth with a radial wedge: both jaws end as 3 mm thick tips
L = 60.0
wedge = (cq.Workplane("YZ")
         .polyline([(0, 0),
                    (-L * math.sin(HALF), -L * math.cos(HALF)),
                    (L * math.sin(HALF), -L * math.cos(HALF))])
         .close()
         .extrude(WIDTH))
ring = ring.cut(wedge)

# ---------------- straight tail + lever down the -Y side ----------------
lever = (cq.Workplane("YZ")
         .moveTo(LEV_YIN, CUT_Z)
         .lineTo(LEV_YOUT, CUT_Z)
         .lineTo(LEV_YOUT, LEVER_END)
         .lineTo(LEV_YIN, LEVER_END)
         .close()
         .extrude(WIDTH))

part = ring.union(lever)

# lead-in chamfer on the free jaw (bar wedges it open)
part = part.edges(cq.selectors.BoxSelector((-1.0, 6.0, -4.8), (WIDTH + 1.0, 7.8, -2.8))).chamfer(1.2)

# rounded thumb end on the lever
part = (part.edges("|X")
        .edges(cq.selectors.BoxSelector((-1.0, -20.0, LEVER_END - 2.0),
                                        (WIDTH + 1.0, 20.0, LEVER_END + 2.0)))
        .fillet(1.4))

part = part.translate((-WIDTH / 2.0, 0, 0))
result = part