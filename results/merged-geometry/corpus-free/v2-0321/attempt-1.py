import cadquery as cq
from math import cos, sin, radians

# ---- revolved pot body ------------------------------------------------
# profile points are (radius, height) in the XZ plane, revolved about Z
profile = [
    (0.0, 0.0),      # bottom centre
    (34.5, 0.0),     # bottom outer edge (before chamfer)
    (36.0, 1.6),     # chamfered foot edge
    (48.0, 82.0),    # outer wall, top
    (50.5, 86.0),    # rim flare start
    (50.5, 92.0),    # rim top, outer
    (46.0, 92.0),    # rim top, inner
    (33.0, 4.0),     # inner wall down to floor
    (0.0, 4.0),      # inner floor centre
]

pot = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0), (0, 1))
)

# ---- cat ears on the rim ---------------------------------------------
ear_profile = [(44.8, 86.5), (51.2, 86.5), (49.2, 101.0), (46.8, 101.0)]
ear = (
    cq.Workplane("XZ")
    .polyline(ear_profile)
    .close()
    .extrude(3.5, both=True)
)
pot = pot.union(ear).union(ear.mirror("YZ"))

# ---- drainage holes ---------------------------------------------------
ring = [(17 * cos(radians(a)), 17 * sin(radians(a))) for a in range(0, 360, 60)]
drain = (
    cq.Workplane("XY").workplane(offset=6)
    .pushPoints(ring).circle(2.4).extrude(-8)
)
centre = cq.Workplane("XY").workplane(offset=6).circle(3.5).extrude(-8)

result = pot.cut(drain).cut(centre)