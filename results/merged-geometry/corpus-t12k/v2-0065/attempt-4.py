import cadquery as cq

# ---------- parameters ----------
PLATE_L   = 110.0   # X
PLATE_W   = 40.0    # Y
PLATE_T   = 3.5     # Z (wall contact face on the bed)
R_CORNER  = 5.0

CHAN_HW   = 4.5     # channel half width  (9 mm channel)
WALL_T    = 2.4     # side wall thickness
WALL_H    = 8.0     # side wall height above plate
LIP_H     = 3.0     # retaining lip height
LIP_IN    = 1.4     # how far the lip overhangs inward
LIP_TOP_T = 1.3     # lip thickness at its tip
CLIP_LEN  = 14.0    # clip length along Y
CLIP_X    = [-30.0, 0.0, 30.0]

SCREW_X   = 46.0
SCREW_D   = 4.2
CSK_D     = 8.4

z0 = PLATE_T
zw = z0 + WALL_H
zl = zw + LIP_H

# ---------- base plate ----------
plate = (
    cq.Workplane("XY")
    .rect(PLATE_L, PLATE_W)
    .extrude(PLATE_T)
    .edges("|Z").fillet(R_CORNER)
    .edges(">Z").chamfer(0.8)
)

# ---------- clips ----------
for xc in CLIP_X:
    for s in (1, -1):
        xi = xc + s * CHAN_HW                    # wall inner face
        xo = xc + s * (CHAN_HW + WALL_T)         # wall outer face
        lt = xi + s * LIP_TOP_T                  # lip outer face at wall top
        lt_t = lt - s * LIP_IN                   # lip outer face at tip
        tip = xi - s * LIP_IN                    # lip inner tip
        pts = [
            (xi, z0 - 0.6),
            (xo, z0 - 0.6),
            (xo, zw),
            (lt, zw),
            (lt_t, zl),
            (tip, zl - 1.0),
            (xi, zw),
        ]
        clip = (
            cq.Workplane("XZ")
            .polyline(pts).close()
            .extrude(CLIP_LEN / 2.0, both=True)
        )
        plate = plate.union(clip)

# ---------- screw holes with countersink ----------
for sx in (-SCREW_X, SCREW_X):
    hole = (
        cq.Workplane("XY", origin=(sx, 0, 0))
        .circle(SCREW_D / 2.0).extrude(PLATE_T + 2.0)
    )
    csk = (
        cq.Workplane("XY", origin=(sx, 0, PLATE_T))
        .circle(CSK_D / 2.0)
        .workplane(offset=-CSK_D / 2.0 + SCREW_D / 2.0)
        .circle(SCREW_D / 2.0)
        .loft()
    )
    plate = plate.cut(hole).cut(csk)

result = plate.clean()