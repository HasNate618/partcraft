import cadquery as cq

# ---------------------------------------------------------------
# Desk-edge cable clip for a 25 mm tabletop
# Installed orientation: X = depth into the desk, Z = up, Y = along edge
# ---------------------------------------------------------------
L = 60.0          # clamp length along the table edge
WALL = 4.0        # nominal wall thickness
TABLE = 25.0      # tabletop thickness

SPRING = 3.0                  # spring gap -> throat is 3 mm under the table
THROAT = TABLE - SPRING       # 22 mm rest opening, clip must spring open 3 mm

TOP_LEN = 44.0                # top jaw reach over the desk
BOT_LEN = 30.0                # bottom jaw reach under the desk
SPINE_HI = 4.0                # spine top (above the tabletop plane)
SPINE_LO = -28.0              # spine bottom

# ---- C-clamp cross-section (X-Z), extruded along Y ----
pts = [
    (-WALL, SPINE_HI),        # spine, top outer
    (TOP_LEN, SPINE_HI),      # top jaw, upper face
    (TOP_LEN, SPINE_HI - 2),  # lead-in chamfer at the mouth (top jaw)
    (TOP_LEN - 4, 0.0),       # ... down to the tabletop plane
    (0.0, 0.0),               # underside of top jaw -> spine inner face
    (0.0, -THROAT),           # spine inner face, back of the throat (22 mm)
    (21.0, -THROAT),          # bottom jaw inner face
    (21.8, -THROAT + 0.9),    # retaining lip: ramp up
    (24.2, -THROAT + 0.9),    # retaining lip: crest (grips the table underside)
    (25.0, -THROAT),          # retaining lip: ramp down
    (BOT_LEN, -THROAT - 2),   # lead-in chamfer at the mouth (bottom jaw)
    (BOT_LEN, SPINE_LO),      # bottom jaw tip face
    (0.0, SPINE_LO),          # bottom face back to the spine
    (-WALL, SPINE_LO),        # spine bottom
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(L)
    .translate((0, L / 2, 0))          # centre the 60 mm length on Y
)

# ---- raised cable channel boss on top of the top jaw ----
# boss: X 14..30 (8 mm channel + 4 mm walls each side), Z 4..14
boss = cq.Workplane("XY").box(16, 30, 10).translate((22, 0, 9))
body = body.union(boss)

# ---- 30 mm long cable channel, 8 mm wide opening, round bed for a 6 mm cable ----
channel = (
    cq.Workplane("XZ")
    .moveTo(18, 14)                    # rim, left wall
    .lineTo(18, 11)
    .threePointArc((22, 7), (26, 11))  # R4 semicircular bed
    .lineTo(26, 14)                    # rim, right wall
    .close()
    .extrude(32)
    .translate((0, 16, 0))             # through both ends in Y
)
body = body.cut(channel)

# ---- print orientation: stand the part on its end face (no supports) ----
result = body.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 14, 30))