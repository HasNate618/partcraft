import cadquery as cq

# ---------------------------------------------------------------
# Desk-edge cable clip for a 25 mm tabletop
# Installed orientation: X = depth into the desk, Z = up, Y = along edge
# ---------------------------------------------------------------
L = 60.0          # clamp length along the table edge
TABLE = 25.0      # tabletop thickness
SPRING = 3.0      # 3 mm spring gap: lower jaw is 3 mm proud at the mouth

# ---- C-clamp cross-section (X-Z), extruded along Y ----
pts = [
    (-4.0,   4.0),    # spine, top outer corner
    (44.0,   4.0),    # top jaw, upper face
    (44.0,   2.0),    # mouth chamfer (entry clearance for the table corner)
    (41.0,   0.0),    # ... down to the tabletop plane
    (0.0,    0.0),    # underside of top jaw -> spine inner face
    (0.0,  -TABLE),   # throat = 25 mm at the spine (snug seat, cannot be less)
    (24.0, -TABLE + SPRING),   # lower jaw spring ramp: 3 mm proud at the mouth
    (29.0, -25.8),             # lead-in nose chamfer of the lower jaw
    (29.0, -29.8),             # lower jaw tip face (4 mm)
    (24.0, -26.5),             # underside of the spring leaf
    (0.0,  -30.0),             # lower jaw root underside
    (-4.0, -30.0),             # spine bottom
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(L)
    .translate((0, L / 2, 0))          # centre the 60 mm length on Y
)

# ---- raised cable-channel boss on top of the top jaw ----
# 8 mm channel + 4 mm wall each side = 16 mm wide, 30 mm long, 10 mm tall
boss = cq.Workplane("XY").box(16, 30, 10).translate((22, 0, 9))
body = body.union(boss)

# ---- 30 mm cable channel, 8 mm opening, R4 bed for a 6 mm cable ----
channel = (
    cq.Workplane("XZ")
    .moveTo(18, 14)                    # rim, left wall
    .lineTo(18, 11)
    .threePointArc((22, 7), (26, 11))  # semicircular cable bed
    .lineTo(26, 14)                    # rim, right wall
    .close()
    .extrude(32)
    .translate((0, 16, 0))             # open at both ends in Y
)
body = body.cut(channel)

# ---- print orientation: stand on one end face, no supports ----
result = body.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 14, 30))