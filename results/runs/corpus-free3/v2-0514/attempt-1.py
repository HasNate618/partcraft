import cadquery as cq
import math

# ------------------------------------------------------------------
# Steep-angle drawing tablet stand
#   * printed flat on its base plate, no supports needed
#   * tablet rests in the V-corner formed by the base plate and the
#     70 deg inclined back rest, front lip catches the lower edge
# ------------------------------------------------------------------
W        = 180.0          # overall width  (X)
BASE_D   = 115.0          # base depth    (Y)
BASE_T   = 5.0            # base plate thickness
ANG      = 70.0           # tablet angle from horizontal (steep)
CY       = 72.0           # Y of the incline/base corner
TOP_Z    = 105.0          # overall height of the back rest
LIP_F    = 50.0           # front face of the lip
LIP_B    = 57.0           # back face of the lip (tablet side)
LIP_TOP  = 15.0           # lip top height
BACK_Y   = 111.0          # front face of the rear stiffening panel
PLATE_T  = 6.5            # horizontal thickness of floor of the incline

t = 1.0 / math.tan(math.radians(ANG))          # dy per dz  (tan 20deg)
HY = CY + (TOP_Z - BASE_T) * t                 # incline meets the top face

outer = [
    (0.0,    0.0),
    (BASE_D, 0.0),
    (BASE_D, TOP_Z),
    (HY,     TOP_Z),
    (CY,     BASE_T),
    (LIP_B,  BASE_T),
    (LIP_B,  LIP_TOP),
    (54.0,   LIP_TOP),
    (LIP_F,  11.0),
    (LIP_F,  BASE_T),
    (0.0,    BASE_T),
]

body = cq.Workplane("YZ").polyline(outer).close().extrude(W)

# hollow the back rest out from behind -> stays a closed, stiff box
# and leaves the incline underside as a 20deg-from-vertical overhang
oy      = CY + PLATE_T
z_close = BASE_T + (BACK_Y - oy) / t
cut_pts = [(oy, BASE_T), (BACK_Y, BASE_T), (BACK_Y, z_close)]

cutter = (cq.Workplane("YZ")
          .polyline(cut_pts).close()
          .extrude(W + 2.0)
          .translate((-1.0, 0.0, 0.0)))

result = body.cut(cutter)