import cadquery as cq
from math import tan, radians, sqrt, pi

L, W, H, T, R = 260.0, 200.0, 15.0, 1.5, 8.0
DRAFT = radians(2.0)
INSET = H * tan(DRAFT)
S = 1.0 / sqrt(2.0)

def rrect(length, width, radius, z):
    a, b = length/2.0 - radius, width/2.0 - radius
    hx, hy = length/2.0, width/2.0
    return (cq.Workplane("XY", origin=(0, 0, z))
            .moveTo(-a, -hy).lineTo(a, -hy)
            .threePointArc((a + radius*S, -b - radius*S), (hx, -b))
            .lineTo(hx, b)
            .threePointArc((a + radius*S, b + radius*S), (a, hy))
            .lineTo(-a, hy)
            .threePointArc((-a - radius*S, b + radius*S), (-hx, b))
            .lineTo(-hx, -b)
            .threePointArc((-a - radius*S, -b - radius*S), (-a, -hy))
            .close()).wires().val()

outer = cq.Solid.makeLoft([rrect(L-2*INSET, W-2*INSET, R, 0.0), rrect(L, W, R, H)], ruled=True)

# probe: 1 mm slab at mid height -> volume == cross-section area
slab = cq.Workplane("XY").box(400, 400, 1.0).translate((0, 0, 7.5))
probe = outer.intersect(slab.val())

# probe 2: slab near the floor
slab2 = cq.Workplane("XY").box(400, 400, 1.0).translate((0, 0, 0.5))
probe2 = outer.intersect(slab2.val())

print("AREA@7.5 =", probe.Volume())
print("AREA@0.5 =", probe2.Volume())
print("theory@7.5 =", (L-2*INSET+15*tan(DRAFT))*(W-2*INSET+15*tan(DRAFT)) - (4-pi)*R*R)
print("theory@0.5 =", (L-2*INSET+tan(DRAFT))*(W-2*INSET+tan(DRAFT)) - (4-pi)*R*R)
result = probe