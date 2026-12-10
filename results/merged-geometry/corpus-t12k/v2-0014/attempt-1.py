import cadquery as cq

# ---- Desk-edge cable clip -------------------------------------------------
# Cross-section is drawn in the YZ plane and extruded along X (the desk edge
# direction).  Desk top surface = Z 0, desk front face = Y 0, desk body Y < 0.
W          = 22.0     # width along the desk edge
T_TOP      = 5.0      # thickness of the arm that lies on the desk top
PLATE_IN   = -36.0    # how far the top arm reaches inboard over the desk
SPINE_OUT  = 6.0      # outer face of the spine
SPINE_TOP  = 18.0     # top of the back fence
SPINE_BOT  = -34.0    # bottom of the spine
CRADLE_TOP = 13.0     # top plane of the cable cradle
CRADLE_IN  = -30.0    # inboard face of the cradle
GROOVE_R   = 4.5      # cable grooves (holds 4-8 mm cables)
TONGUE_TH  = 2.4      # thin springy lower jaw
SLOPE      = (30.0 - 16.0) / 36.0   # jaw taper: 30 mm at the mouth, 16 mm deep
RIB_H      = 1.2      # grip rib on the lower jaw

# ---- main prismatic body --------------------------------------------------
profile = [
    (PLATE_IN, 0.0),
    (0.0, 0.0),
    (0.0, SPINE_BOT),
    (SPINE_OUT, SPINE_BOT),
    (SPINE_OUT, SPINE_TOP),
    (0.0, SPINE_TOP),
    (0.0, CRADLE_TOP),
    (CRADLE_IN, CRADLE_TOP),
    (CRADLE_IN, T_TOP),
    (PLATE_IN, T_TOP),
]
body = cq.Workplane("YZ").polyline(profile).close().extrude(W)

# ---- springy lower jaw (overlaps 2 mm into the spine so the fuse is solid) -
def zt(y):
    """top surface of the lower jaw"""
    return -30.0 + SLOPE * (2.0 - y)

tongue_pts = [
    (2.0, -30.0),
    (-26.0, zt(-26.0)),
    (-26.0, zt(-26.0) + RIB_H),
    (-30.0, zt(-30.0) + RIB_H),
    (-30.0, zt(-30.0)),
    (-34.0, zt(-34.0)),
    (-34.0, zt(-34.0) - TONGUE_TH),
    (2.0, -30.0 - TONGUE_TH),
]
tongue = cq.Workplane("YZ").polyline(tongue_pts).close().extrude(W)

# ---- two cable grooves ----------------------------------------------------
grooves = (
    cq.Workplane("YZ", origin=(-1, 0, 0))
    .pushPoints([(-8.5, CRADLE_TOP), (-21.5, CRADLE_TOP)])
    .circle(GROOVE_R)
    .extrude(W + 2)
)

result = body.union(tongue).cut(grooves)