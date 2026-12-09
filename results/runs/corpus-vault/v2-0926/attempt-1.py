import cadquery as cq
from math import sin, cos, radians

# ---------------- parameters (mm) ----------------
OD = 60.0                 # outside diameter
R_OD = OD / 2.0           # 30
WIDTH = 30.0              # overall width
HUB_LEN = 5.0             # hub protrusion each side
HUB_D = 24.0              # hub diameter
R_HUB = HUB_D / 2.0
BORE_D = 8.0
R_BORE = BORE_D / 2.0

GROOVE_DEPTH = 3.0        # radial depth of each groove
GROOVE_PITCH = 10.0       # groove centre-to-centre spacing
R_ROOT = 1.2              # rounded groove root radius (for 2 mm cord)
OPEN_HALF = 2.6           # half of groove opening width at the OD

BODY_HALF = (WIDTH - 2.0 * HUB_LEN) / 2.0   # 10.0 half-width of grooved body
R_BOT = R_OD - GROOVE_DEPTH                 # 27.0 groove bottom
R_ARC = R_BOT + R_ROOT                      # 28.2 root-arc centre radius
A = radians(60.0)                           # root arc half sweep
R_TAN = R_ARC - R_ROOT * cos(A)             # 27.6 flank/root tangent radius
Z_TAN = R_ROOT * sin(A)                     # 1.0392 tangent axial offset
GZ = GROOVE_PITCH / 2.0                     # 5.0 groove centre offset

# ---------------- profile in the r-z plane ----------------
prof = (
    cq.Workplane("XZ")
    .moveTo(R_BORE, -WIDTH / 2)          # bore, bottom face
    .lineTo(R_HUB, -WIDTH / 2)           # bottom hub face
    .lineTo(R_HUB, -BODY_HALF)           # hub wall
    .lineTo(R_OD, -BODY_HALF)            # body lower edge
    # --- groove 1 (z = -5) ---
    .lineTo(R_OD, -GZ - OPEN_HALF)
    .lineTo(R_TAN, -GZ - Z_TAN)
    .threePointArc((R_BOT, -GZ), (R_TAN, -GZ + Z_TAN))
    .lineTo(R_OD, -GZ + OPEN_HALF)
    # --- land between grooves ---
    .lineTo(R_OD, GZ - OPEN_HALF)
    # --- groove 2 (z = +5) ---
    .lineTo(R_TAN, GZ - Z_TAN)
    .threePointArc((R_BOT, GZ), (R_TAN, GZ + Z_TAN))
    .lineTo(R_OD, GZ + OPEN_HALF)
    .lineTo(R_OD, BODY_HALF)             # body upper edge
    .lineTo(R_HUB, BODY_HALF)            # top hub
    .lineTo(R_HUB, WIDTH / 2)
    .lineTo(R_BORE, WIDTH / 2)
    .close()
)

# revolve about the pulley axis (local y = global Z)
result = prof.revolve(360.0, (0, 0, 0), (0, 1, 0))