import cadquery as cq

# ------------------------------------------------------------------
# Wedge doorstop: slides under the door and jams it before the door
# can hit the wall.  Prints flat on its base, no supports needed.
# ------------------------------------------------------------------
L       = 118.0   # length, nose -> heel
W       = 46.0    # width
H       = 33.0    # heel height
NOSE_X  = 7.0     # nose face
NOSE_Z  = 3.0     # nose height
R_HEEL  = 12.0    # heel corner radius (plan view)
R_TOP   = 6.0     # top back edge radius
SLOT_W  = 4.0     # grip slot width
SLOT_D  = 3.5     # grip slot depth
SLOT_P  = 8.0     # grip slot pitch
SLOT_N  = 9       # number of grip slots
SLOT_X0 = 31.0    # first slot centre

# --- side profile in the XZ plane (x = length, z = height) ---------
profile = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(L, 0.0)
    .lineTo(L, H)
    .spline([(0.55 * L, 0.55 * H), (NOSE_X, NOSE_Z)], includeCurrent=True)
    .lineTo(0.0, 0.0)
    .close()
)

body = profile.extrude(W).translate((0.0, W / 2.0, 0.0))

# --- soften the heel ----------------------------------------------
body = body.faces(">Y").edges(">X").fillet(R_HEEL)
body = body.faces("<Y").edges(">X").fillet(R_HEEL)
body = body.edges("|Y").edges(">Z").fillet(R_TOP)

# --- soften the nose lip -------------------------------------------
nose_edge = cq.selectors.BoxSelector((NOSE_X - 1.0, -W, NOSE_Z - 1.0),
                                     (NOSE_X + 1.0, W, NOSE_Z + 1.0))
body = body.edges(nose_edge).fillet(2.0)

# --- grip slots in the sole (bite into carpet / hard floor) --------
for i in range(SLOT_N):
    xc = SLOT_X0 + i * SLOT_P
    slot = (
        cq.Workplane("XY")
        .box(SLOT_W, W + 12.0, SLOT_D + 1.0, centered=(True, True, False))
        .translate((xc, 0.0, -1.0))
    )
    body = body.cut(slot)

# --- lanyard hole through the heel ---------------------------------
hole = (
    cq.Workplane("YZ")
    .center(0.0, 20.0)
    .circle(3.0)
    .extrude(30.0)
    .translate((95.0, 0.0, 0.0))
)
body = body.cut(hole)

result = body