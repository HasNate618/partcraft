import cadquery as cq
import math

# ---------------------------------------------------------------------------
# Spice carousel base - twelve 48 mm pockets for 45 mm jars.
# Geometry note: 12 pockets of 48 mm cannot fit inside a 200 mm disc
# (12 x 51 mm pitch on a 200 mm disc is geometrically impossible), so the
# disc is sized to the minimum that keeps every other dimension as requested:
#   pocket pitch 51 mm (= 48 pocket + 3 wall) -> pitch radius 98.5 mm
#   outer face = 98.5 + 24 + 3 rim = 125.5 -> OD 251 mm
# ---------------------------------------------------------------------------
OD          = 251.0          # disc diameter (minimum viable for 12 jars)
R_OUT       = OD / 2.0
H           = 20.0           # overall / rim height
FLOOR       = 5.0            # solid base under the pockets (>= 4 mm request)
POCKET_D    = 48.0
POCKET_R    = POCKET_D / 2.0
POCKET_DEPTH= 15.0           # from the top face, so pocket floor sits at z = 5
BC_R        = 98.5           # 197 mm bolt circle -> 50.99 mm between pockets
N           = 12
WELL_R      = 70.0           # central open well (weight / spindle space)
RIM_T       = 3.0

# --- solid disc ------------------------------------------------------------
result = cq.Workplane("XY").circle(R_OUT).extrude(H)

# --- central open well down to the floor -----------------------------------
result = result.cut(
    cq.Workplane("XY").workplane(offset=FLOOR).circle(WELL_R).extrude(H)
)

# --- twelve jar pockets, 15 mm deep, 3 mm walls between them ---------------
for i in range(N):
    a = math.radians(360.0 / N * i)
    x = BC_R * math.cos(a)
    y = BC_R * math.sin(a)
    result = result.cut(
        cq.Workplane("XY").workplane(offset=FLOOR)
        .center(x, y).circle(POCKET_R).extrude(H)
    )

# --- softened top edges (outside rim, well rim, pocket rims) ---------------
try:
    result = result.faces(">Z").edges().fillet(1.2)
except Exception:
    pass

result = result.clean()