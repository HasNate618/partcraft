import cadquery as cq

# ---- Desk-edge cable clip -------------------------------------------------
# Cross-section drawn in the YZ plane, extruded along X (the desk edge dir).
# Desk top surface = Z 0, desk edge face = Y 0, desk body Y < 0.
W          = 22.0     # width along the desk edge
T_TOP      = 5.0      # thickness of the arm lying on the desk top
PLATE_IN   = -36.0    # inboard reach of the top arm
SPINE_OUT  = 6.0      # outer face of the spine
SPINE_TOP  = 18.0     # top of the back fence
SPINE_BOT  = -22.0    # bottom of the spine
CRADLE_TOP = 13.0     # top plane of the cable cradle
CRADLE_IN  = -30.0    # inboard face of the cradle
GROOVE_R   = 4.5      # cable grooves: seats 4 - 8 mm cables
TONGUE_TH  = 2.2      # thin springy lower jaw
Y_ROOT     = 2.0      # lower jaw root (buried 2 mm into the spine)
Y_MOUTH    = -34.0    # free, flared tip of the lower jaw
G_ROOT     = 19.0     # jaw gap at the spine (relief)
G_THROAT   = 16.5     # jaw gap at the grip throat
G_MOUTH    = 30.0     # jaw gap at the flared entry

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
body = (
    cq.Workplane("YZ")
    .polyline(profile)
    .close()
    .vertices()
    .fillet2D(1.2)
    .extrude(W)
)

# ---- springy lower jaw: relief at the spine, throat, then a 31 deg flare ---
tongue_pts = [
    (Y_ROOT, -G_ROOT),
    (-12.0, -G_THROAT),
    (Y_MOUTH, -G_MOUTH),
    (Y_MOUTH, -G_MOUTH - TONGUE_TH),
    (Y_ROOT, -G_ROOT - TONGUE_TH),
]
tongue = (
    cq.Workplane("YZ")
    .polyline(tongue_pts)
    .close()
    .vertices()
    .fillet2D(0.7)
    .extrude(W)
)

# ---- two cable grooves ----------------------------------------------------
grooves = (
    cq.Workplane("YZ", origin=(-1, 0, 0))
    .pushPoints([(-8.5, CRADLE_TOP), (-21.5, CRADLE_TOP)])
    .circle(GROOVE_R)
    .extrude(W + 2)
)

result = body.union(tongue).cut(grooves)