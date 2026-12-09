import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W        = 130.0     # overall width (X)
D        = 122.0     # base depth (Y)
H        = 12.0      # base slab height
LIP_T    = 12.0      # front lip thickness
LIP_H    = 34.0      # front lip height above the table
CHAN     = 10.0      # tablet channel width (Y)
LEAN     = 15.0      # tablet lean-back from vertical (deg)
SUP_H    = 100.0     # rear support height above the base top
SUP_T    = 9.0       # rear support thickness (perpendicular)
R_CORNER = 8.0       # base corner radius
R_TOP    = 3.0       # top edge rounding
R_IN     = 2.0       # inside fillet radius

POCK     = 20.0      # ballast pocket cell
RIB      = 3.0       # rib between pockets
POCK_D   = 6.0       # pocket depth
COLS = ROWS = 5

rad = math.radians(LEAN)
t   = math.tan(rad)

y_lip_in  = -D/2 + LIP_T                     # inner face of front lip
y_sup_f   = y_lip_in + CHAN                  # support front face at base top
y_sup_b   = y_sup_f + SUP_T/math.cos(rad)    # support back face at base top
y_sup_f_t = y_sup_f + SUP_H*t                # support front face at its top
y_sup_b_t = y_sup_b + SUP_H*t                # support back face at its top
z_top     = H + SUP_H

# side profile (local x = Y, local y = Z), extruded across the width
profile = [
    (-D/2, 0.0),
    ( D/2, 0.0),
    ( D/2, H),
    (y_sup_b_t, z_top),
    (y_sup_f_t, z_top),
    (y_sup_f, H),
    (y_lip_in, H),
    (y_lip_in, LIP_H),
    (-D/2, LIP_H),
]

stand = (cq.Workplane("YZ")
         .polyline(profile).close()
         .extrude(W)
         .translate((-W/2, 0, 0)))

# rounded vertical corners: intersect with a rounded-rectangle prism
plan = (cq.Workplane("XY").rect(W, D).extrude(z_top + 5)
        .edges("|Z").fillet(R_CORNER))
stand = stand.intersect(plan)

# ballast pockets in the underside (fill with coins / M8 washers, tape over)
pitch = POCK + RIB
cells = [((i - (COLS-1)/2.0)*pitch, (j - (ROWS-1)/2.0)*pitch)
         for i in range(COLS) for j in range(ROWS)]
pockets = (cq.Workplane("XY", origin=(0, 0, -1))
           .pushPoints(cells).rect(POCK, POCK)
           .extrude(POCK_D + 1))
stand = stand.cut(pockets)

# small inside fillets where the lip and the back rest meet the base
def band(y0, z0, half=0.3, xlim=56.0):
    return cq.selectors.BoxSelector((-xlim, y0-half, z0-half), (xlim, y0+half, z0+half))

for yy in (y_lip_in, y_sup_f, y_sup_b):
    stand = stand.edges(band(yy, H)).fillet(R_IN)

# round the top of the lip and the top of the back rest
stand = stand.edges(cq.selectors.BoxSelector(
    (-W/2-1, -D/2-1, LIP_H-0.4), (W/2+1, D/2+1, LIP_H+0.4))).fillet(R_TOP)
stand = stand.edges(cq.selectors.BoxSelector(
    (-W/2-1, -D/2-1, z_top-0.4), (W/2+1, D/2+1, z_top+0.4))).fillet(R_TOP)

# cable notch in the lip + shallow relief in the channel floor for a plug
stand = stand.cut(cq.Workplane("XY").box(16, 30, 24, centered=(True, True, False))
                  .translate((0, -D/2, 18)))
stand = stand.cut(cq.Workplane("XY").box(20, 12, 3, centered=(True, True, False))
                  .translate((0, -44, 9)))

result = stand