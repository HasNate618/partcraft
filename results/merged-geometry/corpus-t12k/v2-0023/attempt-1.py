import cadquery as cq
import math

# ---------------- parameters ----------------
plate_r   = 35.0    # 70 mm diameter
plate_t   = 6.0     # plate thickness
pocket_r  = 29.0    # sticky pad pocket (leaves 6 mm rim)
pocket_d  = 2.0     # 2 mm deep recess

rod_r     = 4.0     # 8 mm thick hook
ball_r    = 7.5     # 15 mm ball tip
R         = 18.0    # bend radius of the hook
ANG       = 110.0   # total bend (deg): arm -> up-turned tip
L         = 25.586  # straight arm length

# geometry of the bend, computed in the XZ plane (y = 0)
a   = math.radians(ANG)
ex  = L + R * math.sin(a)          # 42.5
ez  = R - R * math.cos(a)          # 24.156
mx  = L + R * math.sin(a / 2.0)
mz  = R - R * math.cos(a / 2.0)

# ---------------- plate ----------------
# back face at x = -plate_t, front (smooth) face at x = 0
plate = cq.Workplane("YZ").circle(plate_r).extrude(-plate_t)
# soften the outer front rim only (back face stays flat for the pad/wall)
plate = plate.edges(">X").fillet(3.0)

# ---------------- 2 mm recessed pad pocket on the back ----------------
pocket = (
    cq.Workplane("YZ")
    .workplane(offset=-plate_t)
    .circle(pocket_r)
    .extrude(-pocket_d)
)
plate = plate.cut(pocket)

# ---------------- hook (swept 8 mm rod) ----------------
path = (
    cq.Workplane("XZ")
    .moveTo(-2.0, 0.0)                       # start inside the plate
    .lineTo(L, 0.0)
    .threePointArc((mx, mz), (ex, ez))
    .wire()
)

hook = cq.Workplane("YZ").circle(rod_r).sweep(path, transition="round")

# 15 mm ball tip, centred on the end of the arm
ball = cq.Workplane("XZ").center(ex, ez).circle(ball_r).extrude(-ball_r, both=True).translate((0, 0, 0))
ball = cq.Workplane("XY").workplane(offset=ez).center(ex, 0).sphere(ball_r)

solid = plate.union(hook).union(ball)

# smooth flare where the rod grows out of the front face
solid = solid.edges(cq.selectors.NearestToPointSelector((0, 0, rod_r))).fillet(5.0)

result = solid