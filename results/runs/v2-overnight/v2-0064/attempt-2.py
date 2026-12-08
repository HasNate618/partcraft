import cadquery as cq

# U-shaped yoke bracket, all dimensions in mm.
# Base: 90 wide (X) x 90 deep (Y) x 10 thick (Z), centered on origin, Z from 0 to 10.
# Arms: 15 thick (X), 55 tall above base top (Z 10..65), inner gap 45 (X +/-22.5),
#       50 deep (Y -25..25), inset 7.5 from base side edges.
# Gussets: 7 thick triangular ribs behind each arm on the outer face,
#          20 long in Y (25..45), 45 tall at the arm tapering to the base.
# Mounting holes: 4 x 5.5 dia through the base on a 60 (X) x 70 (Y) pattern,
#          chosen so all holes clear the arms and gussets.

base = cq.Workplane("XY").box(90, 90, 10, centered=(True, True, False))

# Two arms, inner faces at X = +/-22.5 (45 gap for the motor body)
armR = cq.Workplane("XY").box(15, 50, 55, centered=(True, True, False)).translate((30, 0, 10))
armL = cq.Workplane("XY").box(15, 50, 55, centered=(True, True, False)).translate((-30, 0, 10))

# Triangular gussets behind each arm (rear, +Y), on the outer faces, within the base ledge
gR = cq.Workplane("YZ").polyline([(25, 10), (45, 10), (25, 55)]).close().extrude(7).translate((37.5, 0, 0))
gL = cq.Workplane("YZ").polyline([(25, 10), (45, 10), (25, 55)]).close().extrude(7).translate((-44.5, 0, 0))

result = base.union(armR).union(armL).union(gR).union(gL)

# Four 5.5 mm mounting holes on a 60 x 70 pattern, through the base only
holes = (
    cq.Workplane("XY")
    .pushPoints([(30, 35), (30, -35), (-30, 35), (-30, -35)])
    .circle(2.75)
    .extrude(12)
    .translate((0, 0, -1))
)
result = result.cut(holes)

print("valid:", result.val().isValid())
bb = result.val().BoundingBox()
print("bbox: X %.3f  Y %.3f  Z %.3f" % (bb.xlen, bb.ylen, bb.zlen))
print("bbox min: (%.3f, %.3f, %.3f)  max: (%.3f, %.3f, %.3f)" % (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax))