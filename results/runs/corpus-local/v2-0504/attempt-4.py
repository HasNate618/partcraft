import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BW, BD, BT = 96.0, 112.0, 8.0       # base plate: width(X), depth(Y), thickness
COL_W   = 60.0                      # body width in X
TH      = 14.0                      # body thickness in Y
ZB      = BT - 4.0                  # body starts inside the base for a clean fuse
Z_LEDGE = 118.0                     # height of the cradle floor (phone bottom)
Z_TOP   = 200.0                     # top of the backrest
TILT    = 14.0                      # backrest lean from vertical (deg)
LEDGE_D = 16.0                      # cradle floor depth (Y)
LIP_T   = 5.0                       # front retaining lip thickness (Y)
LIP_H   = 14.0                      # how high the lip stands above the floor
OUT_D   = LEDGE_D + LIP_T           # outer face of the lip
LIP_TOP = Z_LEDGE + LIP_H

dy      = (Z_TOP - Z_LEDGE) * math.tan(math.radians(TILT))
y_btop  = -TH - dy                  # back face of backrest at the top
y_ftop  = -dy                       # front face of backrest at the top
z_ramp  = LIP_TOP - 2.0 * OUT_D     # 45 deg self-supporting underside

# ---------------- base ----------------
base = (
    cq.Workplane("XY")
    .box(BW, BD, BT, centered=(True, True, False))
    .edges("|Z").fillet(16)
)
base = base.faces(">Z").edges().fillet(2.5)

# ---------------- column + backrest + lip (side profile, extruded in X) ----------------
body = (
    cq.Workplane("YZ")
    .moveTo(-TH, ZB)                 # bottom back
    .lineTo(-TH, Z_LEDGE)            # up the back of the column
    .lineTo(y_btop, Z_TOP)           # up the back of the leaning backrest
    .lineTo(y_ftop, Z_TOP)           # top face
    .lineTo(0.0, Z_LEDGE)            # down the phone-support face
    .lineTo(LEDGE_D, Z_LEDGE)        # cradle floor
    .lineTo(LEDGE_D, LIP_TOP)        # up the inside of the retaining lip
    .lineTo(OUT_D, LIP_TOP)          # lip top
    .lineTo(OUT_D, LIP_TOP - OUT_D)  # outer face of the lip
    .lineTo(0.0, z_ramp)             # 45 deg ramp back into the column
    .lineTo(0.0, ZB)                 # down the front of the column
    .close()
    .extrude(COL_W)
    .translate((-COL_W / 2.0, 0.0, 0.0))
)

stand = base.union(body)

# ---------------- charging cable notch through the front lip ----------------
notch = (
    cq.Workplane("XY")
    .box(12.0, 18.0, 60.0, centered=(True, False, False))
    .translate((0.0, 8.0, 100.0))
)
stand = stand.cut(notch)

# ---------------- soften the top of the backrest ----------------
stand = stand.faces(">Z").edges().fillet(3.0)

result = stand