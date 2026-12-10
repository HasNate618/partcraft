import cadquery as cq
import math

# ---------------- towel-bar end-stop clip ----------------
# snaps over a round towel bar and carries an upright blade
# that stops the towel from sliding off the end of the bar.

BAR_D   = 22.0        # assumed towel bar diameter
R_IN    = BAR_D / 2.0 # clamp bore radius
R_OUT   = R_IN + 3.0  # clamp outer radius (3 mm wall)
HALF_W  = 7.5         # clamp half width along the bar (15 mm band)
LIP_IN  = 82.0        # inner lip corner angle, measured from straight down
LIP_OUT = 70.0        # outer lip corner angle
FIN_R   = 13.0        # saddle radius where the blade meets the clamp
FIN_T   = 2.5         # blade half thickness (5 mm)
FIN_TOP = 40.5        # blade top, above the bar axis

def pt(r, deg):
    a = math.radians(deg)
    return (r * math.sin(a), -r * math.cos(a))

A = pt(R_IN,  LIP_IN)
B = pt(R_OUT, LIP_OUT)
C = pt(R_OUT, 360.0 - LIP_OUT)
D = pt(R_IN,  360.0 - LIP_IN)

# clamp band: 220 deg wrap, mouth opening downward, funnelled lips for snap-on
clamp = (cq.Workplane("YZ")
         .moveTo(*A)
         .lineTo(*B)
         .threePointArc((0, R_OUT), C)
         .lineTo(*D)
         .threePointArc((0, R_IN), A)
         .close()
         .extrude(HALF_W, both=True))

# blade: foot buried in the clamp shell, straight sides, full-radius top
fin = (cq.Workplane("YZ")
       .moveTo(-7.5, 11.5)
       .lineTo(7.5, 11.5)
       .lineTo(7.5, 33.0)
       .threePointArc((0, FIN_TOP), (-7.5, 33.0))
       .close()
       .extrude(FIN_T, both=True))

result = clamp.union(fin).clean()

# flatten the two lip tips so the part has real first-layer pads to sit on
foot_cut = cq.Workplane("XY").box(200, 200, 100).translate((0, 0, -54.0))
result = result.cut(foot_cut)