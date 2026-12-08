import cadquery as cq

# Round palm-grip furniture knob for a kitchen drawer.
# Overall: ~32.4 mm max diameter, ~26.6 mm tall, mushroom/dome profile.
# Blind hole on the back for an M4 machine screw (4.2 mm dia, 14 mm deep)
# with a countersunk lead-in chamfer.

R_MAX = 16.2          # widest radius of the grip
R_BASE = 13.5         # radius of flat back face
H = 26.6              # total height
HOLE_D = 4.2          # M4 clearance screw hole
HOLE_DEPTH = 14.0

# Outer grip profile (radius, height) revolved around Z.
# Gentle waist near the back, swelling to a full palm bulge,
# then a smooth dome to the top.
result = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_BASE - 1.2, 0)
    # rounded back rim (1.2 mm radius arc, tangent to the flat back)
    .threePointArc((R_BASE - 1.2 + 1.2 * 0.7071, 1.2 - 1.2 * 0.7071), (R_BASE, 1.2))
    .spline(
        [
            (15.2, 2.5),
            (16.1, 7.0),
            (R_MAX, 12.0),
            (15.0, 17.5),
            (12.0, 22.0),
            (7.0, 25.2),
            (2.5, 26.4),
            (0, H),
        ],
        includeCurrent=True,
    )
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

# Soften the back rim so it feels comfortable in the palm
result = result.edges(cq.NearestToPointSelector((R_BASE, 0, 0))).fillet(1.2)

# Countersunk lead-in for the screw, then the blind screw hole
lead_in = cq.Solid.makeCone(3.0, HOLE_D / 2, 1.2, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
result = result.cut(cq.Workplane(obj=lead_in))

hole = cq.Workplane("XY").circle(HOLE_D / 2).extrude(HOLE_DEPTH)
result = result.cut(hole)

# Small conical drill point at the bottom of the blind hole
drill_tip = cq.Solid.makeCone(
    HOLE_D / 2, 0, 2.0, cq.Vector(0, 0, HOLE_DEPTH), cq.Vector(0, 0, 1)
)
result = result.cut(cq.Workplane(obj=drill_tip))

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)