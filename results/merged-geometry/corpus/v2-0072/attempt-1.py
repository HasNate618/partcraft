import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W       = 110.0   # width along the bench length (also print height when laid on its side)
GAP     = 56.0    # jaw opening = bench pad thickness it swallows
TOP_T   = 6.0     # top jaw plate thickness
LEAF_T  = 3.5     # bottom leaf thickness (springy)
ARM_TOP = 78.0    # how far the top jaw reaches over the pad
ARM_BOT = 62.0    # how far the bottom leaf reaches under the pad
WALL    = 9.0     # outer wall / lip thickness
LIP_H   = 42.0    # barrier height above the pad top face
TOOTH_H = 2.0     # grip ridge height  -> effective grip gap = GAP - TOOTH_H
TOOTH_W = 3.5     # grip ridge width along X
FLARE_X = 14.0    # length of the flared lead-in at the leaf tip
FLARE_A = 16.0    # flare angle (deg)

# z = 0 is the top surface of the bench pad, pad underside at z = -GAP
# x = 0 is the outer edge of the pad, +x is inboard over the pad, -x is outboard (lip side)
bot = -(GAP + LEAF_T)

d  = (math.cos(math.radians(-FLARE_A)), math.sin(math.radians(-FLARE_A)))
bx = ARM_BOT - FLARE_X

P = [
    (-WALL, bot),                              # outer wall, bottom
    (bx, bot),                                 # underside of the leaf
    (bx + FLARE_X * d[0], bot + FLARE_X * d[1]),   # flared tip, outer corner
    (bx + FLARE_X * d[0], -GAP + FLARE_X * d[1]),  # flared tip, inner corner
    (bx, -GAP),                                # inner face of the leaf
    (0.0, -GAP),                               # pad edge, bottom
    (0.0, 0.0),                                # pad edge, top
    (ARM_TOP, 0.0),                            # top jaw resting on the pad
    (ARM_TOP, TOP_T),                          # top jaw tip
    (0.0, TOP_T),                              # back along the top jaw
    (0.0, LIP_H),                              # inner face of the lip
    (-WALL, LIP_H),                            # top of the lip
]

result = cq.Workplane("XZ").polyline(P).close().extrude(W)

# grip ridges, full width so the part stays a clean prism (printable on its side)
for x0 in (14.0, 30.0, 46.0):
    result = result.union(
        cq.Workplane("XZ")
        .moveTo(x0 + TOOTH_W / 2, -TOOTH_H / 2)
        .rect(TOOTH_W, TOOTH_H)
        .extrude(W)
    )
    result = result.union(
        cq.Workplane("XZ")
        .moveTo(x0 + TOOTH_W / 2, -GAP + TOOTH_H / 2)
        .rect(TOOTH_W, TOOTH_H)
        .extrude(W)
    )

result = result.clean()

# lay it on its side for printing: width becomes the vertical axis, no overhangs
result = result.rotate((0, 0, 0), (1, 0, 0), -90)

bb = result.val().BoundingBox()
print("bbox x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f" % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
print("volume %.1f mm^3" % result.val().Volume())