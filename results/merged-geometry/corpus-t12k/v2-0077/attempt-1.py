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

# blade: saddle base embedded 1 mm into the band, tapering upright fin
fin = (cq.Workplane("YZ")
       .moveTo(-FIN_R, 0)
       .threePointArc((0, FIN_R), (FIN_R, 0))
       .lineTo(8.0, 32.0)
       .threePointArc((0, FIN_TOP), (-8.0, 32.0))
       .lineTo(-FIN_R, 0)
       .extrude(FIN_T, both=True))

result = clamp.union(fin)