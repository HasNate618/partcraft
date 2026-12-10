import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
h_total      = 88.0     # overall height incl. rim
ro_bot       = 40.0     # outer radius at base
ro_top       = 54.0     # outer radius where rim starts
rim_r        = 56.5     # rim outer radius
rim_base_z   = 76.0     # z where rim starts
rim_top_z    = 88.0     # top face of rim
inner_top_r  = 52.5     # inner radius at top
inner_bot_r  = 37.9     # inner radius at floor
floor_wall_z = 8.0      # interior floor height at the wall
floor_mid_z  = 5.0      # interior floor height at centre (dished)

# ---------------- revolved body ----------------
pts = [
    (0.0,        0.0),          # axis, bottom
    (38.5,       0.0),          # flat base
    (ro_bot,     1.5),          # bottom chamfer
    (ro_top,     rim_base_z),   # tapered outer wall
    (rim_r,      rim_base_z + 4.0),   # rim flares out (40 deg, printable)
    (rim_r,      rim_top_z),    # rim outer vertical
    (inner_top_r, rim_top_z),   # rim top face
    (inner_bot_r, floor_wall_z),# tapered inner wall
    (0.0,        floor_mid_z),  # dished interior floor
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---------------- drainage ----------------
cut_len = 14.0
start_z = -1.0

centre_drain = (
    cq.Workplane("XY", origin=(0, 0, start_z))
    .circle(3.5)
    .extrude(cut_len)
)

ring_pts = [
    (24.0 * math.cos(2 * math.pi * i / 6), 24.0 * math.sin(2 * math.pi * i / 6))
    for i in range(6)
]
ring_drain = (
    cq.Workplane("XY", origin=(0, 0, start_z))
    .pushPoints(ring_pts)
    .circle(2.25)
    .extrude(cut_len)
)

pot = body.cut(centre_drain).cut(ring_drain)

# soften rim lip and interior floor junction
pot = pot.edges(">Z").fillet(1.2)
pot = pot.edges(cq.selectors.NearestToPointSelector((37.9, 0, 8.0))).fillet(3.0)

result = pot