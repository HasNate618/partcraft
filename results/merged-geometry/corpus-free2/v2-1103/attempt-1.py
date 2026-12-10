import cadquery as cq
import math

# ---------------------------------------------------------------
# Replacement oven knob - push-fit onto a 6 mm "D" valve spindle
# Print orientation: flat underside on the bed (socket opens down)
# ---------------------------------------------------------------

BORE_D     = 6.2    # socket diameter (clearance for 6 mm shaft)
FLAT_Y     = 2.1    # distance of D-flat plane from axis -> across flats 5.2
BORE_DEPTH = 15.0   # socket depth
H_TOTAL    = 26.0

# ---------- revolved outer body ----------
profile = [
    (0.0,  0.0),
    (21.4, 0.0),
    (22.5, 1.2),
    (22.5, 12.0),
    (21.0, 14.0),
    (19.0, 17.0),
    (17.0, 20.5),
    (15.5, 22.8),
    (14.2, 24.6),
    (12.5, 25.6),
    (10.5, 25.9),
    (7.5,  26.0),
    (0.0,  26.0),
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

# ---------- D-shaped socket ----------
bore = (
    cq.Workplane("XY")
    .workplane(offset=-0.5)
    .circle(BORE_D / 2.0)
    .extrude(BORE_DEPTH + 0.5)
)

flat_cut = (
    cq.Workplane("XY")
    .workplane(offset=-0.5)
    .center(0, FLAT_Y + 2.5)
    .rect(20.0, 5.0)
    .extrude(BORE_DEPTH + 0.5)
)

# lead-in chamfer at the socket mouth
lead_in = (
    cq.Workplane("XY")
    .workplane(offset=-0.5)
    .circle(3.9)
    .workplane(offset=2.6)
    .circle(BORE_D / 2.0)
    .loft()
)

body = body.cut(bore).cut(flat_cut).cut(lead_in)

# ---------- 12 grip flutes around the skirt ----------
FLUTE_R     = 2.6
FLUTE_ORBIT = 23.4
for i in range(12):
    a = math.radians(i * 30.0)
    cx = FLUTE_ORBIT * math.cos(a)
    cy = FLUTE_ORBIT * math.sin(a)
    cutter = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(cx, cy)
        .circle(FLUTE_R)
        .extrude(19.0)
    )
    body = body.cut(cutter)

# ---------- raised pointer arrow on top (points +Y, same side as the D-flat) ----------
arrow_pts = [
    (-2.3, -8.5),
    (2.3, -8.5),
    (2.3, 3.5),
    (4.6, 3.5),
    (0.0, 10.5),
    (-4.6, 3.5),
    (-2.3, 3.5),
]
arrow = (
    cq.Workplane("XY")
    .workplane(offset=25.2)
    .polyline(arrow_pts)
    .close()
    .extrude(3.0)
)
body = body.union(arrow)

result = body