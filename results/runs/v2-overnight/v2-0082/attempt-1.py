import cadquery as cq

# Triangular shelf bracket, millimetres.
# Frame: wall at x=0, up = +Y, lateral = Z.
# Overall: 90 mm tall (flange 82 + arm 8), 70 mm deep (X), arm 25 wide (Z).

H = 90.0      # total height
D = 70.0      # depth of arm / triangle base
T = 8.0       # web / flange / arm thickness
FW = 10.0     # back flange width (protrusion from wall)
AW = 25.0     # arm width (lateral)
RIB = 6.0     # gusset rib thickness
HOLE_D = 5.0  # screw hole diameter
HOLE_SP = 40.0

arm_t = 8.0                 # arm plate thickness
flange_h = H - arm_t        # flange height below arm = 82

# Back flange: 10 wide x 82 tall x 8 thick, against the wall
flange = cq.Workplane("XY").box(FW, flange_h, T, centered=(False, False, True))

# Web: triangular plate, 8 mm thick, vertical leg on flange, top under arm
web = (cq.Workplane("XY")
       .polyline([(FW, 0), (FW, flange_h), (D, flange_h)])
       .close().extrude(T).translate((0, 0, -T / 2)))

# Horizontal arm: 70 deep x 25 wide x 8 thick on top
arm = (cq.Workplane("XY")
       .box(D, arm_t, AW, centered=(False, False, True))
       .translate((0, flange_h, 0)))

# Gusset rib: 6 mm thick triangular rib on the front face of the web,
# diagonally bracing the flange/arm corner
rib = (cq.Workplane("XY")
       .polyline([(FW, flange_h), (FW, flange_h - 42), (FW + 45, flange_h)])
       .close().extrude(RIB).translate((0, 0, T / 2)))

result = flange.union(web).union(arm).union(rib)

# Two 5 mm screw holes through the arm, 40 mm apart along the depth
for xh in (D / 2 - HOLE_SP / 2, D / 2 + HOLE_SP / 2):
    cyl = cq.Solid.makeCylinder(HOLE_D / 2, arm_t + 10,
                                cq.Vector(xh, flange_h - 5, 0), cq.Vector(0, 1, 0))
    result = result.cut(cq.Workplane(obj=cyl))

# 3 mm fillet where the flange front face meets the arm underside
result = result.edges(
    cq.selectors.BoxSelector((FW - 0.5, flange_h - 0.5, -T / 2 - 0.5),
                             (FW + 0.5, flange_h + 0.5, T / 2 + 0.5))
).fillet(3)

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen)