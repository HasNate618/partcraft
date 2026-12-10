import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W       = 170.0     # overall width  (X)
D       = 105.0     # overall depth  (Y, +Y = back)
H       = 135.0     # overall height (Z)
WALL    = 8.0       # shell wall thickness
TILT    = 20.0      # tablet recline, degrees from vertical
SHELF_Z = 15.0      # shelf height the tablet's bottom edge rests on
LIP_T   = 8.0       # lip thickness in Y
LIP_H   = 35.0      # lip top height
GAP     = 18.0      # shelf depth behind lip (tablet thickness allowance)
CABLE_W = 26.0      # cable pass-through width
CABLE_H = 26.0      # cable pass-through height
R_BACK  = 7.0       # outer radius, back vertical corners
R_TOP   = 3.0       # outer radius, top perimeter

t = math.radians(TILT)
ix0, iz0 = LIP_T + GAP, SHELF_Z          # bottom of the tablet backrest incline
iy1 = ix0 + (H - iz0) * math.tan(t)      # where incline meets the top face

# ---------------- outer body ----------------
outer_pts = [
    (0.0, 0.0),
    (D, 0.0),
    (D, H),
    (iy1, H),
    (ix0, iz0),          # incline down to the shelf
    (LIP_T, SHELF_Z),    # shelf (tablet bottom edge sits here)
    (LIP_T, LIP_H),      # back face of the retaining lip
    (0.0, LIP_H),        # lip top
]
body = (cq.Workplane("YZ")
        .polyline(outer_pts).close()
        .extrude(W / 2.0, both=True))

# ---------------- soften outer edges while still a plain prism ----------------
body = body.faces(">Y").edges("|Z").fillet(R_BACK)   # back vertical corners
body = body.faces(">Z").edges().fillet(R_TOP)        # top perimeter

# ---------------- hollow cavity, open at the bottom ----------------
ixi = ix0 + WALL * math.cos(t)           # inner incline = incline offset WALL inward
izi = iz0 - WALL * math.sin(t)
yc0 = ixi + (0.0 - izi) / math.cos(t) * math.sin(t)
yct = ixi + ((H - WALL) - izi) / math.cos(t) * math.sin(t)

cav_pts = [
    (yc0, 0.0),
    (D - WALL, 0.0),
    (D - WALL, H - WALL),
    (yct, H - WALL),
]
body = body.cut(cq.Workplane("YZ")
                .polyline(cav_pts).close()
                .extrude(W / 2.0 - WALL, both=True))

# ---------------- cable pass-through notch in the lip ----------------
notch = (cq.Workplane("XY")
         .box(CABLE_W, LIP_T + 2.0, CABLE_H + 2.0)
         .translate((0.0, LIP_T / 2.0, CABLE_H / 2.0 - 1.0)))
body = body.cut(notch)

result = body