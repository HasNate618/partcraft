import cadquery as cq

# --- parameters (mm) ---
W, H, T = 200.0, 150.0, 3.0          # frame outer size, plate thickness
OW, OH = 160.0, 110.0                # central opening
R_OUT, R_IN = 10.0, 6.0              # corner radii (outer / opening)
GAP = 2.0                            # clip gap above frame front face
TAB_T = 1.5                          # clip tab thickness
CLIP_L = 15.0                        # clip length projecting inward
CLIP_W = 14.0                        # clip width
RISER_T = 2.5                        # clip riser thickness
HOLE_D = 10.0                        # finger hole diameter
HOLE_X, HOLE_Y = 87.0, 63.0          # finger hole centres (top corners)

# --- frame plate with central opening ---
plate = cq.Workplane("XY").box(W, H, T, centered=(True, True, False))
plate = plate.edges("|Z").fillet(R_OUT)
opening = cq.Workplane("XY").box(OW, OH, T + 2.0, centered=(True, True, False))
opening = opening.edges("|Z").fillet(R_IN).translate((0, 0, -1.0))
body = plate.cut(opening).val()

# --- four clips: riser on the frame face at the opening rim, tab
#     projecting 15 mm inward with a 2 mm gap underneath for the bag edge ---
clips = []
for ang in (0, 90, 180, 270):
    riser = (
        cq.Workplane("XY")
        .box(RISER_T, CLIP_W, GAP + TAB_T + 1.0, centered=(False, True, False))
        .translate((OW / 2, 0, T - 1.0))
        .val()
    )
    tab = (
        cq.Workplane("XY")
        .box(CLIP_L + RISER_T, CLIP_W, TAB_T, centered=(False, True, False))
        .translate((OW / 2 - CLIP_L, 0, T + GAP))
        .val()
    )
    clip = riser.fuse(tab).clean()
    if ang:
        clip = clip.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang)
    clips.append(clip)

body = body.fuse(*clips).clean()

# --- two 10 mm finger holes at the top corners ---
for sx in (-1, 1):
    pin = (
        cq.Workplane("XY").moveTo(sx * HOLE_X, HOLE_Y)
        .circle(HOLE_D / 2).extrude(T + 4.0).translate((0, 0, -2.0)).val()
    )
    body = body.cut(pin)

result = cq.Workplane("XY").newObject([body])