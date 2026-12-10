import cadquery as cq

# ------------------------------------------------------------------
# Wedge doorstop - slides under the door and jams it before the door
# leaf can reach the wall.  Prints flat on its sole, no supports.
# ------------------------------------------------------------------
L        = 118.0   # length, nose -> heel
W        = 46.0    # width
H        = 33.0    # heel height
TIP_X    = 3.5     # nose chisel end
TIP_Z    = 5.0     # nose chisel end
FACE_Z   = 1.5     # vertical micro-facet at the very tip
R_HEEL   = 12.0    # heel corner radius (plan view)
R_TOP    = 6.0     # heel top edge radius
SLOT_W   = 4.0     # grip slot width
SLOT_D   = 3.5     # grip slot depth
SLOT_P   = 8.0     # grip slot pitch
SLOT_N   = 9       # number of grip slots
SLOT_X0  = 31.0    # first slot centre

# --- side profile in the XZ plane (x = length, z = height) ---------
profile = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(L, 0.0)
    .lineTo(L, H)
    .lineTo(TIP_X, TIP_Z)
    .lineTo(0.0, FACE_Z)
    .close()
)

body = profile.extrude(W).translate((0.0, W / 2.0, 0.0))

# --- soften the heel ----------------------------------------------
body = body.faces(">Y").edges(">X").fillet(R_HEEL)
body = body.faces("<Y").edges(">X").fillet(R_HEEL)
body = body.edges("|Y").edges(">Z").fillet(R_TOP)

# --- soften the nose chisel ---------------------------------------
body = body.edges(cq.selectors.BoxSelector((TIP_X - 1.0, -W, TIP_Z - 1.0),
                                          (TIP_X + 1.0, W, TIP_Z + 1.0))).fillet(2.0)
body = body.edges(cq.selectors.BoxSelector((-1.0, -W, FACE_Z - 0.9),
                                          (1.0, W, FACE_Z + 0.9))).fillet(0.7)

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
    .center(0.0, 19.0)
    .circle(3.0)
    .extrude(30.0)
    .translate((95.0, 0.0, 0.0))
)
body = body.cut(hole)

result = body