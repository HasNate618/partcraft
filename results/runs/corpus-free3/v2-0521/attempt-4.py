import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
R_BASE = 34.0            # base radius -> O68, fits most cup holders
H_BASE = 45.0            # depth of insertion into the cup holder
TILT   = 13.0            # backrest lean-back angle from vertical (deg)
T      = math.tan(math.radians(TILT))
W      = 60.0            # cradle width before cylindrical trim
T_BACK = 10.0            # backrest wall thickness (horizontal)
YF0    = -12.0           # backrest front face y at z = H_BASE
Y_LIP  = -24.0           # lip front face y
Z_LIP  = 62.0            # tray floor height
Z_TOP  = 128.0           # top of backrest
Y_BACK = 30.0            # back face y where it meets the base top
R_CLIP = 33.5            # cylindrical trim radius (just inside base)

def yf(z):
    """y of the backrest front face at height z"""
    return YF0 + T * (z - H_BASE)

# ---------------- base that drops into the cup holder ----------------
base = (
    cq.Workplane("XY")
    .circle(R_BASE - 2.5)               # O63 at the bottom, easy to drop in
    .workplane(offset=H_BASE)
    .circle(R_BASE)                     # O68 at the top for a snug grip
    .loft()
)
base = base.edges("<Z").chamfer(2.0)

# ---------------- phone cradle: L profile extruded across X ----------------
pts = [
    (Y_LIP, H_BASE),                    # lip front bottom
    (Y_LIP, Z_LIP),                     # lip front top
    (yf(Z_LIP), Z_LIP),                 # inner corner of the tray
    (yf(Z_TOP), Z_TOP),                 # front face top
    (yf(Z_TOP) + T_BACK, Z_TOP),        # back face top
    (Y_BACK, H_BASE),                   # back face meets base top
]

cradle = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(W)
    .translate((-W / 2, 0, 0))
)

# trim the cradle to a cylinder so its footprint never overhangs the base
clip = cq.Workplane("XY").circle(R_CLIP).extrude(Z_TOP + 10)
cradle = cradle.intersect(clip)

result = base.union(cradle)

# charging-cable notch through the lip (front-centre of the tray)
notch = (
    cq.Workplane("XY")
    .workplane(offset=54.0)
    .center(0.0, -20.5)
    .rect(12.0, 11.0)
    .extrude(14.0)
)
result = result.cut(notch)

# soften the top edge of the backrest
result = result.faces(">Z").edges().chamfer(1.5)

# cove fillet in the inside corner where the phone sits
try:
    result = (
        result.edges(cq.selectors.NearestToPointSelector((0.0, yf(Z_LIP), Z_LIP)))
        .fillet(3.0)
    )
except Exception:
    result = result