import cadquery as cq

# ------------------------- parameters (mm) -------------------------
BASE_DIA     = 200.0   # base disc diameter
BASE_THK     = 8.0     # base disc thickness
POST_DIA     = 18.0    # central post diameter
POST_H       = 90.0    # post height (base top -> plate underside)
PLATE_DIA    = 120.0   # top plate diameter
PLATE_THK    = 6.0     # top plate thickness
HOLE_DIA     = 4.0     # mounting hole diameter
BOLT_CIRCLE  = 80.0    # mounting hole bolt circle diameter
GUSSET_THK   = 5.0     # gusset thickness
GUSSET_DROP  = 45.0    # gusset vertical reach down the post
GUSSET_REACH = 50.0    # gusset radial reach from the axis
JUNCTION_R   = 4.0     # fillet radius where post meets base
EMBED        = 1.5     # gusset overlap into post/plate (robust union)

post_r      = POST_DIA / 2.0
plate_r     = PLATE_DIA / 2.0
z_plate_bot = BASE_THK + POST_H          # 98
z_top       = z_plate_bot + PLATE_THK    # 104
arc_o       = JUNCTION_R * 2 ** -0.5   # arc mid-point offset (45 deg on the fillet)

# ------------------------- main body (solid of revolution) -------------------------
result = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(BASE_DIA / 2.0, 0.0)
    .lineTo(BASE_DIA / 2.0, BASE_THK)
    .lineTo(post_r + JUNCTION_R, BASE_THK)
    .threePointArc(
        (post_r + JUNCTION_R - arc_o, BASE_THK + JUNCTION_R - arc_o),
        (post_r, BASE_THK + JUNCTION_R),
    )
    .lineTo(post_r, z_plate_bot)
    .lineTo(plate_r, z_plate_bot)
    .lineTo(plate_r, z_top)
    .lineTo(0.0, z_top)
    .close()
    .revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
)

# ------------------------- 4 gussets, offset 45 deg from the holes -------------------------
gusset = (
    cq.Workplane("XZ")
    .polyline(
        [
            (post_r - EMBED, z_plate_bot - GUSSET_DROP),
            (post_r - EMBED, z_plate_bot + EMBED),
            (GUSSET_REACH, z_plate_bot + EMBED),
        ]
    )
    .close()
    .extrude(GUSSET_THK / 2.0, both=True)
)

for angle in (45.0, 135.0, 225.0, 315.0):
    result = result.union(gusset.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), angle))

# ------------------------- 4x 4 mm mounting holes on 80 mm bolt circle -------------------------
hole_pts = [
    (BOLT_CIRCLE / 2.0, 0.0),
    (0.0, BOLT_CIRCLE / 2.0),
    (-BOLT_CIRCLE / 2.0, 0.0),
    (0.0, -BOLT_CIRCLE / 2.0),
]
result = result.faces(">Z").workplane().pushPoints(hole_pts).hole(HOLE_DIA)

# ------------------------- 1 mm chamfer on the bed-contact rim -------------------------
result = result.faces("<Z").edges().chamfer(1.0)