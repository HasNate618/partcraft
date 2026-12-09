import cadquery as cq
import math

# ---------------------------------------------------------------
# Cup-holder phone stand
#  * tapered plug drops into the cup holder (54 -> 68 mm)
#  * 45 deg flare up to a 100 mm flange that rests on the rim
#  * extruded holder: leaning back plate + tray + front lip + rails
#  * prints upright, no supports
# ---------------------------------------------------------------
TILT = 12.0                     # deg, back plate lean from vertical
t = math.tan(math.radians(TILT))

# ---------------- plug + flared flange (solid of revolution) ----------
PNT = [
    (0.0, 0.0),
    (26.0, 0.0),      # plug bottom  (52 dia)
    (34.0, 28.0),     # plug top     (68 dia)
    (50.0, 42.0),     # 45 deg flare
    (50.0, 44.0),     # flange rim
    (0.0, 44.0),
]
base = (
    cq.Workplane("XZ")
    .polyline(PNT)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---------------- holder: side profile extruded along X ---------------
W = 92.0             # overall width
POCKET = 13.0        # pocket depth (plate face -> lip inner face)
LIP_T = 3.5          # lip thickness
LIP_H = 20.0         # lip height
PH = 100.0           # back plate height
PT = 9.0             # back plate thickness (horizontal)
Z0 = 43.0            # holder base plane (1 mm buried in the flange)

A = (-PT, 0.0)                        # bottom rear
B = (POCKET + LIP_T, 0.0)             # bottom front
C = (POCKET + LIP_T, LIP_H)           # lip top, front
D = (POCKET, LIP_H)                   # lip top, inner
E = (POCKET, 0.0)                     # pocket floor, front
F = (0.0, 0.0)                        # plate base, front
G = (-PH * t, PH)                     # plate top, front
H = (-PH * t - PT, PH)                # plate top, rear

holder = (
    cq.Workplane("YZ")
    .polyline([A, B, C, D, E, F, G, H])
    .close()
    .extrude(W / 2.0, both=True)
    .translate((0, 0, Z0))
)

# ---------------- side rails, embedded into the plate -----------------
rail = (
    cq.Workplane("XY")
    .box(6.0, 20.0, 12.0, centered=False)     # x,y,z sizes
    .translate((W / 2 - 6.0, -4.0, 42.0))     # x 40..46, y -4..16, z 42..54
)
holder = holder.union(rail).union(rail.mirror("YZ"))

result = base.union(holder).clean()

# ---------------- charging-cable notch in the lip ---------------------
notch = (
    cq.Workplane("XY")
    .box(14.0, 8.0, 12.1, centered=False)
    .translate((-7.0, 11.0, 43.9))          # x -7..7, y 11..19, z 43.9..56
)
result = result.cut(notch)

# ---------------- soften all long (X-parallel) edges ------------------
result = result.edges("|X").chamfer(1.0)