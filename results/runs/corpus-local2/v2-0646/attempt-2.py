import cadquery as cq

# ---------------------------------------------------------------- cross-section
# Working coordinates:  X = depth (desk edge at X=0, desk is in -X)
#                       Z = up   (desk top at Z=0, desk underside at Z=-20)
#                       Y = along the desk edge (70 mm, centred)
#
# Profile (X,Z), a single closed, non-self-intersecting loop:
#   top arm  Z  0.. 4          (rests on the tabletop, 4 mm wall)
#   throat   Z -20..0 , X -12..10   -> 20 mm tabletop gap
#   lower jaw Z -24..-20       (4 mm spring leaf, grip face at Z=-20)
#   flex slot      : 3 mm at the root (X=2..10) opening to 5 mm clamp gap at
#                    the mouth (X=-12)
#   lower web      : 4 mm wall, follows the slot taper
#   outboard block X 10..22    (houses the vertical cable channels)
pts = [
    (-12,   4),   # A top arm, inboard top
    ( 22,   4),   # B top arm, outboard top
    ( 22, -31),   # C outboard bottom
    (  2, -31),   # D web bottom
    (-12, -33),   # E mouth, web bottom
    (-12, -29),   # F mouth, web top   (5 mm clamp gap)
    (  2, -27),   # G slot ramp end
    ( 10, -27),   # H slot root, bottom (3 mm flex slot)
    ( 10, -24),   # I slot root, top
    (-12, -24),   # J jaw underside at the mouth
    (-12, -20),   # K jaw grip face at the mouth
    ( 10, -20),   # L jaw grip face against the block
    ( 10,   0),   # M block face / throat ceiling
    (-12,   0),   # N throat ceiling at the mouth
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(70)
    .translate((0, 35, 0))
)

# ------------------------------------------------------- two vertical cable slots
# 8 mm wide (Y), 25 mm deep (Z), centres 15 mm apart, cut down through the top
# arm into the outboard block, leaving a 4 mm back wall (X 18..22).
for yc in (-7.5, 7.5):
    cut = (
        cq.Workplane("XY")
        .box(8, 8, 25, centered=False)
        .translate((10, yc - 4, -21))
    )
    body = body.cut(cut)

# --------------------------------------------------- rubber-grip ribs (inside face)
rib_xs = [-8, -4, 0, 4, 8]
for x in rib_xs:
    # rib on the flexible jaw's grip face, 0.8 mm proud, 1.2 mm wide
    body = body.union(
        cq.Workplane("XY")
        .box(1.2, 70, 1.3, centered=False)
        .translate((x - 0.6, -35, -20.5))
    )
    # rib on the underside of the top arm
    body = body.union(
        cq.Workplane("XY")
        .box(1.2, 70, 1.3, centered=False)
        .translate((x - 0.6, -35, -0.8))
    )

result = body