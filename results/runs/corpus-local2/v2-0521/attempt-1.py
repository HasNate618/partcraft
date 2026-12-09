import cadquery as cq
import math

# ---------------------------------------------------------------
# Cup holder phone stand
#  - tapered plug that drops into a cup holder (54 -> 68 mm dia)
#  - 45 deg flared skirt = flange that rests on the cup holder rim
#  - extruded "valley" holder: back plate + tray + front lip
#  - printed upright, no supports required
# ---------------------------------------------------------------

TILT = 12.0          # deg, back plate lean
t = math.tan(math.radians(TILT))

# ---------------- plug + flare (revolution) ----------------
PNT = [
    (0.0, 0.0),
    (27.0, 0.0),      # plug bottom  (54 dia)
    (34.0, 28.0),     # plug top     (68 dia)
    (50.0, 44.0),     # flare, 45 deg -> flange rim 100 dia
    (0.0, 44.0),
]
base = (
    cq.Workplane("XZ")
    .polyline(PNT)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---------------- holder: side profile extruded along X ----------------
W = 92.0             # width of the holder
POCKET = 13.0        # pocket depth (plate face -> lip inner face)
LIP_T = 3.0          # lip thickness
LIP_H = 20.0         # lip height
PH = 100.0           # back plate height
PT = 9.0             # back plate thickness (horizontal)

A = (-PT, 0.0)                                  # bottom rear
B = (POCKET + LIP_T, 0.0)                       # bottom front
C = (POCKET + LIP_T, LIP_H)                     # lip top front
D = (POCKET, LIP_H)                             # lip top inner
E = (POCKET, 0.0)                               # pocket floor front
F = (0.0, 0.0)                                  # plate base (front)
G = (-PH * t, PH)                               # plate top front
H = (-PH * t - PT, PH)                          # plate top rear

prof = (
    cq.Workplane("YZ")
    .polyline([A, B, C, D, E, F, G, H])
    .close()
    .extrude(W / 2.0, both=True)
)

holder = prof.translate((0, 0, 44.0))

# ---------------- side rails in the pocket ----------------
rail = (
    cq.Workplane("XY")
    .box(6.0, 15.0, 10.0, centered=False)
    .translate((W / 2 - 6.0, 1.0, 44.0))
)
holder = holder.union(rail)
holder = holder.union(rail.mirror("YZ"))

result = base.union(holder)

# ---------------- clean up: fillet outer rim of the flange ----------------
result = result.edges(
    cq.NearestToPointSelector((50.0 * 0.7071, 50.0 * 0.7071, 44.0))
).fillet(3.0)