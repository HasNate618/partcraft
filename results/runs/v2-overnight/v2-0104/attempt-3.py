import cadquery as cq
import math

# Outdoor doorbell button housing
# Overall: 40 mm dia dome, 18 mm tall, 2.5 mm walls
# 30 mm through-hole in base for momentary switch plunger/body
# Gasket groove 1.5 wide x 1 deep, outer edge 2 mm in from rim (r 16.5-18)
# Four M3 standoffs on 28 mm bolt circle (r14), OD 5.5, pilot hole 2.6
# 3 mm wide drainage slot through base wall, two opposing positions
# Dome-to-cylinder edge filleted 2 mm

R_OUT = 20.0          # outer radius (40 mm dia)
H_TOT = 18.0          # total height
H_CYL = 8.0           # cylindrical skirt height, dome cap above
WALL = 2.5            # wall thickness
R_IN = R_OUT - WALL   # 17.5 inner radius

# Outer dome: spherical cap, base r20 at z=8, apex z=18 -> sphere R25, center z=-7
R_SPH = (R_OUT**2 + (H_TOT - H_CYL)**2) / (2 * (H_TOT - H_CYL))  # 25
Z_C = H_TOT - R_SPH                                              # -7

def arc_mid(cx, cz, r, a0, a1):
    am = (a0 + a1) / 2.0
    return (cx + r * math.cos(am), cz + r * math.sin(am))

a0 = math.atan2(H_CYL - Z_C, R_OUT)          # angle of (20,8) on outer sphere
a1 = math.atan2(H_TOT - Z_C, 0.0)            # angle of apex
m = arc_mid(0.0, Z_C, R_SPH, a0, a1)

# Outer solid: revolve profile (0,0)-(20,0)-(20,8)-arc-(0,18)
outer = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_OUT, 0)
    .lineTo(R_OUT, H_CYL)
    .threePointArc(m, (0, H_TOT))
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# Fillet the dome edge (circle r20 at z=8) by 2 mm
outer = outer.edges(
    cq.selectors.BoxSelector((-R_OUT - 1, -R_OUT - 1, H_CYL - 0.5), (R_OUT + 1, R_OUT + 1, H_CYL + 0.5))
).fillet(2.0)

# Inner cavity: floor at z=2.5 (2.5 mm base wall), inner sphere R22.5 same center
R_IN_SPH = R_SPH - WALL                      # 22.5
Z_IN_APEX = Z_C + R_IN_SPH                   # 15.5
z_join = Z_C + math.sqrt(R_IN_SPH**2 - R_IN**2)   # where inner sphere meets r17.5
b0 = math.atan2(z_join - Z_C, R_IN)
b1 = math.atan2(Z_IN_APEX - Z_C, 0.0)
mi = arc_mid(0.0, Z_C, R_IN_SPH, b0, b1)

cavity = (
    cq.Workplane("XZ")
    .moveTo(0, WALL)
    .lineTo(R_IN, WALL)
    .lineTo(R_IN, z_join)
    .threePointArc(mi, (0, Z_IN_APEX))
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

result = outer.cut(cavity)

# 30 mm through-hole in the base for the switch plunger
hole = cq.Workplane("XY").circle(15.0).extrude(4.0).translate((0, 0, -0.5))
result = result.cut(hole)

# Gasket groove on base face: 1.5 wide, 1 deep, outer edge 2 mm in from rim
groove = (
    cq.Workplane("XY")
    .circle(18.0).circle(16.5)
    .extrude(1.5)
    .translate((0, 0, -0.5))
)
result = result.cut(groove)

# Two 3 mm wide drainage slots through the base wall at 90 and 270 degrees
slot = cq.Workplane("XY").box(22.0, 3.0, 4.0, centered=(False, True, False)).translate((0, 0, -0.5))
result = result.cut(slot)
result = result.cut(slot.rotate((0, 0, 0), (0, 0, 1), 180))

# Four M3 standoffs on 28 mm circle: boss OD 5.5, 6 mm tall from inner floor
BOSS_R = 2.75
BC_R = 14.0
z0 = WALL          # inner floor z = 2.5
z1 = z0 + 6.0      # standoff top z = 8.5
for ang in (45, 135, 225, 315):
    x = BC_R * math.cos(math.radians(ang))
    y = BC_R * math.sin(math.radians(ang))
    boss = cq.Workplane("XY").circle(BOSS_R).extrude(6.0).translate((x, y, z0))
    result = result.union(boss)
    # M3 self-tapping pilot hole 2.6 dia, blind, 1 mm of base floor left
    pilot = cq.Workplane("XY").circle(1.3).extrude(5.5).translate((x, y, z0 + 1.0))
    result = result.cut(pilot)

result = result.clean()
print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)