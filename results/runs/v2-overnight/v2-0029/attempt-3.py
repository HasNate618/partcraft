import cadquery as cq
import math

# Desktop headphone stand (all mm)
# Base: 170 x 120 x 14 flat weighted slab, rounded corners
# Post: 28 dia upright, tapering cone into the yoke
# Yoke: 140 deg arc of a torus (major R70, tube r9) concave-up, rounded ends
# Hook: 8 dia J-peg off the post side for an earbud cable

base_t = 14.0
post_r = 14.0
post_top = 147.0          # where the taper cone starts
zc = 230.0                # yoke arc centre height
R = 70.0                  # yoke major radius
tr = 9.0                  # yoke tube radius
half_ang = 70.0           # wedge half-angle from bottom of arc

# --- base ---
base = (
    cq.Workplane("XY")
    .rect(170, 120)
    .extrude(base_t)
    .edges("|Z").fillet(18)
    .edges(">Z").fillet(3)
)

# --- post + blending cone into yoke ---
post = cq.Solid.makeCylinder(post_r, post_top - base_t, cq.Vector(0, 0, base_t), cq.Vector(0, 0, 1))
cone = cq.Solid.makeCone(post_r, 8, 15, cq.Vector(0, 0, post_top), cq.Vector(0, 0, 1))

# --- yoke: torus wedge, concave up, rounded ends ---
torus = cq.Solid.makeTorus(R, tr, cq.Vector(0, 0, zc), cq.Vector(1, 0, 0))
cutbox = cq.Solid.makeBox(400, 400, 120, cq.Vector(-200, -200, zc - R * math.cos(math.radians(half_ang))))
yoke = torus.cut(cutbox)
end_y = R * math.sin(math.radians(half_ang))
end_z = zc - R * math.cos(math.radians(half_ang))
end1 = cq.Solid.makeSphere(tr, cq.Vector(0, end_y, end_z), angleDegrees1=-90, angleDegrees2=90)
end2 = cq.Solid.makeSphere(tr, cq.Vector(0, -end_y, end_z), angleDegrees1=-90, angleDegrees2=90)

# --- side hook for earbud cable (J-peg at z=120) ---
hook_z = 120.0
hook_arm = cq.Solid.makeCylinder(4, 32, cq.Vector(8, 0, hook_z), cq.Vector(1, 0, 0))
hook_tip = cq.Solid.makeCylinder(4, 14, cq.Vector(40, 0, hook_z), cq.Vector(0, 0, 1))
hook_corner = cq.Solid.makeSphere(4, cq.Vector(40, 0, hook_z), angleDegrees1=-90, angleDegrees2=90)
hook_end = cq.Solid.makeSphere(4, cq.Vector(40, 0, hook_z + 14), angleDegrees1=-90, angleDegrees2=90)

result = base
for s in (post, cone, yoke, end1, end2, hook_arm, hook_tip, hook_corner, hook_end):
    result = result.union(s)

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)