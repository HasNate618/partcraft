import cadquery as cq
from cadquery.selectors import BoxSelector

# ---------------------------------------------------------------
# Desk-edge cable clip for a 25 mm tabletop
# Installed orientation: X = depth into the desk, Z = up, Y = along edge
# ---------------------------------------------------------------
L = 60.0              # clamp length along the table edge
TABLE = 25.0          # tabletop thickness
CLEAR = 0.5           # sliding clearance on the tabletop
SEAT = TABLE + CLEAR  # throat height at the back of the clamp (25.5 mm)
SPRING = 3.0          # 3 mm spring gap: lip sits 3 mm proud at the mouth

# ---- C-clamp cross-section (X-Z), extruded along Y ----
pts = [
    (-4.0,  4.0),                # spine, top outer corner
    (44.0,  4.0),                # top jaw, upper face (44 mm reach over the desk)
    (44.0,  2.0),                # mouth chamfer, entry clearance
    (41.0,  0.0),                # ... down to the tabletop plane
    (0.0,   0.0),                # underside of the top jaw -> spine inner face
    (0.0,  -SEAT),               # throat at the spine
    (24.0, -SEAT + SPRING),      # retaining lip: spring ramp, 3 mm proud
    (29.0, -26.3),               # lead-in nose chamfer of the retaining lip
    (29.0, -30.3),               # lower jaw tip face
    (24.0, -27.0),               # underside of the spring leaf
    (0.0,  -30.5),               # lower jaw root underside
    (-4.0, -30.5),               # spine bottom
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(L)
    .translate((0, L / 2, 0))            # centre the 60 mm length on Y
)

# ---- rounded outer edges of the spine (hand-friendly, no sharp corners) ----
for box in [((-4.3, -31, 3.7), (-3.7, 31, 4.3)),
            ((-4.3, -31, -30.8), (-3.7, 31, -30.2))]:
    body = body.edges(BoxSelector(box[0], box[1])).fillet(1.2)

# ---- raised cable-channel boss on top of the top jaw ----
# 8 mm channel + 4 mm wall each side = 16 mm wide, 30 mm long, 10 mm tall
boss = cq.Workplane("XY").box(16, 30, 10).translate((22, 0, 9))
body = body.union(boss)

# ---- 30 mm cable channel, 8 mm opening, R4 bed for a 6 mm cable ----
channel = (
    cq.Workplane("XZ")
    .moveTo(18, 14)                     # rim, wall one side
    .lineTo(18, 11)
    .threePointArc((22, 7), (26, 11))   # semicircular cable bed
    .lineTo(26, 14)                     # rim, other side
    .close()
    .extrude(32)
    .translate((0, 16, 0))              # open at both ends in Y
)
body = body.cut(channel)

# ---- print orientation: stand on one end face, flat, no supports ----
result = body.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 14, 30))