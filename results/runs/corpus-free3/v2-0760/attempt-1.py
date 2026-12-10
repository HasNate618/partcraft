import cadquery as cq

# ------------------------------------------------------------------ params
DEPTH    = 40.0          # arm reach from back plate (X)
WIDTH    = 30.0          # clamp width (Y) -> becomes print height on its side
WALL     = 3.0           # wall thickness
JAW      = 40.0          # jaw opening for desk edge up to 40 mm
BODY_H   = WALL + JAW + WALL      # 46 mm -> top of upper arm
HEIGHT   = 60.0          # overall height incl. cable tower
TOWER_W  = 12.0          # cable tower footprint in X (3 + 6 + 3)
CHAN_W   = 6.0           # cable channel width
CHAN_D   = 8.0           # cable channel depth
SCREW_D  = 5.0           # adjustment screw hole dia
SCREW_X  = 25.0          # screw hole position from back plate

# ------------------------------------------------------- side profile (XZ)
profile_pts = [
    (0.0, 0.0),                     # bottom rear
    (DEPTH, 0.0),                   # bottom front
    (DEPTH, WALL),                  # up front of lower jaw
    (WALL, WALL),                   # back along jaw floor
    (WALL, BODY_H - WALL),          # up inside face (jaw back)
    (DEPTH, BODY_H - WALL),         # forward under upper jaw
    (DEPTH, BODY_H),                # up front of upper jaw
    (TOWER_W, BODY_H),              # back along top of upper jaw
    (TOWER_W, HEIGHT),              # up front of cable tower
    (0.0, HEIGHT),                  # across tower top
]

body = (cq.Workplane("XZ")
        .polyline(profile_pts).close()
        .extrude(WIDTH / 2, both=True))

# ------------------------------------------------------------- cable channel
chan = (cq.Workplane("XZ")
        .moveTo(WALL, HEIGHT - CHAN_D)
        .lineTo(WALL + CHAN_W, HEIGHT - CHAN_D)
        .lineTo(WALL + CHAN_W, HEIGHT + 1.0)
        .lineTo(WALL, HEIGHT + 1.0)
        .close()
        .extrude(WIDTH / 2 + 1.0, both=True))
body = body.cut(chan)

# ------------------------------------------------------ adjustment screw hole
hole = (cq.Workplane("XY").workplane(offset=-1.0)
        .center(SCREW_X, 0.0)
        .circle(SCREW_D / 2)
        .extrude(WALL + 2.0))
body = body.cut(hole)

# ------------------ print orientation: laid flat on its side face (Y up)
result = body.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, HEIGHT, WIDTH / 2))