import cadquery as cq

# ---------------- parameters (mm) ----------------
PIPE_OD  = 25.0        # pipe this clamp fits (3/4" steel pipe / 25 mm conduit)
FIT      = 0.5         # diametral clearance in the bore
BORE_R   = (PIPE_OD + FIT) / 2.0    # 12.75
CLIP_OR  = 18.0        # clip outside radius -> 5.25 mm wall
MOUTH_W  = 22.8        # snap mouth width -> 2.2 mm grip interference
AXIS_Y   = 21.0        # clip axis offset from wall face
CLIP_L   = 36.0        # clip length along the pipe axis

PLATE_W  = 56.0
PLATE_H  = 44.0
PLATE_T  = 8.0
HOLE_X   = 20.0
HOLE_D   = 4.5         # M4 clearance
CSK_D    = 8.0         # M4 countersunk head
CSK_A    = 90.0

T2 = CLIP_L / 2.0 + 2.0

# ---------------- wall plate ----------------
plate = (
    cq.Workplane("XZ")
    .rect(PLATE_W, PLATE_H)
    .extrude(-PLATE_T)                      # wall face y=0, front face y=8
    .edges("|Y")
    .fillet(5.0)                            # rounded plate corners
)
plate = (
    plate.faces(">Y")
    .workplane()
    .pushPoints([(-HOLE_X, 0.0), (HOLE_X, 0.0)])
    .cskHole(HOLE_D, CSK_D, CSK_A, depth=PLATE_T + 0.5)
)

# ---------------- snap clip (C ring) ----------------
ring = cq.Workplane("XY").moveTo(0, AXIS_Y).circle(CLIP_OR).extrude(T2, both=True)
ring = ring.cut(
    cq.Workplane("XY").moveTo(0, AXIS_Y).circle(BORE_R).extrude(T2, both=True)
)
# snap mouth
ring = ring.cut(
    cq.Workplane("XY")
    .moveTo(0, AXIS_Y + CLIP_OR + 2.0)
    .rect(MOUTH_W, 2 * CLIP_OR + 4.0)
    .extrude(T2, both=True)
)
# 45 deg lead-in ramps on both lips
yc = AXIS_Y + (BORE_R ** 2 - (MOUTH_W / 2.0) ** 2) ** 0.5
top = AXIS_Y + CLIP_OR + 4.0
ring = ring.cut(
    cq.Workplane("XY")
    .moveTo(MOUTH_W / 2.0, yc)
    .lineTo(MOUTH_W / 2.0 + 2.0, yc + 2.0)
    .lineTo(MOUTH_W / 2.0 + 2.0, top)
    .lineTo(-(MOUTH_W / 2.0 + 2.0), top)
    .lineTo(-(MOUTH_W / 2.0 + 2.0), yc + 2.0)
    .lineTo(-MOUTH_W / 2.0, yc)
    .close()
    .extrude(T2, both=True)
)

body = plate.union(ring)

# blend where the clip meets the plate
joint = (
    body.edges(cq.selectors.BoxSelector((-13, 7.6, -19.5), (13, 8.4, 19.5)))
    .filterBy(lambda e: e.Length() > 30.0)
)
body = body.fillet(1.2, joint)

result = body