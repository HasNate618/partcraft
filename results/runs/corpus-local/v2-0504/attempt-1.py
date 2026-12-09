import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BW, BD, BT = 104.0, 122.0, 8.0      # base plate: width(X), depth(Y), thickness
COL_W   = 60.0                      # body width in X
TH      = 14.0                      # body thickness in Y
ZB      = BT - 4.0                  # body starts inside the base for a clean fuse
Z_LEDGE = 150.0                     # height of the cradle floor (phone bottom)
Z_TOP   = 260.0                     # top of the backrest
TILT    = 14.0                      # backrest lean from vertical (deg)
LEDGE_D = 24.0                      # how far the front lip sticks out
TIP_T   = 6.0                       # lip thickness at its tip

dy      = (Z_TOP - Z_LEDGE) * math.tan(math.radians(TILT))
y_btop  = -TH - dy                  # back face of backrest at the top
y_ftop  = -dy                       # front face of backrest at the top
z_ramp  = Z_LEDGE - TIP_T - LEDGE_D  # 45 deg self-supporting underside of the lip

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
    .lineTo(LEDGE_D, Z_LEDGE)        # cradle floor out to the lip
    .lineTo(LEDGE_D, Z_LEDGE - TIP_T)  # lip tip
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