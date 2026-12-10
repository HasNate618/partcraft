import cadquery as cq

# ---------------- dimensions (mm) ----------------
PLATE_W = 48.0      # X, across the wall
PLATE_H = 76.0      # Y, vertical on the wall
PLATE_T = 7.0       # Z, thickness / standoff
PLATE_R = 7.0       # corner radius
SCREW_Y = 27.0      # screw spacing (+-)

ARM_Z0 = PLATE_T
ARM_Z1 = 34.0
ARM_W0 = 34.0
ARM_W1 = 26.0
ARM_D = 20.0

CLIP_CZ = 46.0      # bore centre height off the wall face
BORE_R = 13.3       # 26.6 mm bore, fits 22-26 mm broom handles
RING_W = 4.6
ROUT = BORE_R + RING_W
CLIP_D = 20.0       # grip length along the handle
MOUTH_HALF = 10.5   # half width of the snap throat
FLARE = 0.15        # lead-in flare per mm of height
TIP_Z = CLIP_CZ + 9.5   # blunt the gripper tips here

# ---------------- wall plate ----------------
plate = (
    cq.Workplane("XY")
    .rect(PLATE_W, PLATE_H)
    .extrude(PLATE_T)
    .edges("|Z")
    .fillet(PLATE_R)
)

# ---------------- arm (tapered, walls stay near vertical) ----------------
arm = (
    cq.Workplane("XY")
    .workplane(offset=ARM_Z0).rect(ARM_W0, ARM_D)
    .workplane(offset=ARM_Z1 - ARM_Z0).rect(ARM_W1, ARM_D)
    .loft()
)

# ---------------- gripper: C ring extruded across the wall ----------------
ring = (
    cq.Workplane("XZ")
    .center(0, CLIP_CZ)
    .circle(ROUT)
    .circle(BORE_R)
    .extrude(CLIP_D)
    .translate((0, CLIP_D / 2.0, 0))
)

# V shaped snap mouth, opening away from the wall (+Z)
mouth = (
    cq.Workplane("XZ")
    .polyline([
        (-MOUTH_HALF, CLIP_CZ),
        (-MOUTH_HALF - FLARE * 40.0, CLIP_CZ + 40.0),
        (MOUTH_HALF + FLARE * 40.0, CLIP_CZ + 40.0),
        (MOUTH_HALF, CLIP_CZ),
    ])
    .close()
    .extrude(CLIP_D + 10.0)
    .translate((0, (CLIP_D + 10.0) / 2.0, 0))
)

grip = ring.cut(mouth)

# blunt the two gripper tips (also limits print height)
tip_trim = (
    cq.Workplane("XY")
    .workplane(offset=TIP_Z)
    .rect(200, 200)
    .extrude(60.0)
)

grip = grip.cut(tip_trim)

# ---------------- wall screws ----------------
def screw_cutter(y):
    thru = (
        cq.Workplane("XY")
        .center(0, y)
        .circle(2.25)
        .extrude(PLATE_T + 2.0)
        .translate((0, 0, -1.0))
    )
    csk = (
        cq.Workplane("XY")
        .workplane(offset=PLATE_T)
        .center(0, y).circle(4.5)
        .workplane(offset=-2.25)
        .circle(2.25)
        .loft()
    )
    return thru.union(csk)

screw_holes = screw_cutter(SCREW_Y).union(screw_cutter(-SCREW_Y))

result = plate.cut(screw_holes).union(arm).union(grip)