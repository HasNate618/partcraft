import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W       = 170.0     # overall width  (X)
D       = 105.0     # overall depth  (Y, +Y = back)
H       = 135.0     # overall height (Z)
WALL    = 8.0       # shell wall thickness
TILT    = 20.0      # tablet recline, degrees from vertical
SHELF_Z = 15.0      # height of the shelf the tablet bottom edge rests on
LIP_T   = 8.0       # lip thickness in Y
LIP_H   = 35.0      # lip top height
GAP     = 18.0      # shelf depth behind the lip (tablet thickness allowance)
CABLE_W = 26.0      # cable pass-through width
CABLE_H = 26.0      # cable pass-through height

t = math.radians(TILT)
ix0, iz0 = LIP_T + GAP, SHELF_Z          # bottom of the incline (tablet backrest)
iy1 = ix0 + (H - iz0) * math.tan(t)      # where the incline reaches the top

# ---------------- outer body ----------------
outer_pts = [
    (0.0, 0.0),
    (D, 0.0),
    (D, H),
    (iy1, H),
    (ix0, iz0),          # incline down to the shelf
    (LIP_T, SHELF_Z),    # shelf
    (LIP_T, LIP_H),      # back face of lip
    (0.0, LIP_H),        # lip top
]
body = (cq.Workplane("YZ")
        .polyline(outer_pts).close()
        .extrude(W / 2.0, both=True))

# ---------------- hollow cavity (open at the bottom) ----------------
# inner incline = outer incline offset inward by WALL along its normal
ixi = ix0 + WALL * math.cos(t)
izi = iz0 - WALL * math.sin(t)
# inner incline crosses z = 0 and z = H - WALL
yc0 = ixi + (0.0 - izi) / math.cos(t) * math.sin(t)
yct = ixi + ((H - WALL) - izi) / math.cos(t) * math.sin(t)

cav_pts = [
    (yc0, 0.0),
    (D - WALL, 0.0),
    (D - WALL, H - WALL),
    (yct, H - WALL),
]
cavity = (cq.Workplane("YZ")
          .polyline(cav_pts).close()
          .extrude(W / 2.0 - WALL, both=True))
body = body.cut(cavity)

# ---------------- cable pass-through notch in the lip ----------------
notch = (cq.Workplane("XY")
         .box(CABLE_W, LIP_T + 2.0, CABLE_H + 2.0)
         .translate((0.0, LIP_T / 2.0 - 1.0, CABLE_H / 2.0 - 1.0)))
body = body.cut(notch)

# ---------------- finishing: fillets ----------------
try:
    body = body.edges("|Y and >X[-1]").fillet(5.0)
except Exception:
    pass
try:
    body = body.edges("|X and >Z[-1]").fillet(3.0)
except Exception:
    pass

result = body