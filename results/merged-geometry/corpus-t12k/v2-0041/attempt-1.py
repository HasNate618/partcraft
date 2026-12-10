import cadquery as cq

# ---------------- parameters (mm) ----------------
L = 120.0        # length, nose -> heel
W = 40.0         # width
H = 25.0         # height at the heel
NOSE = 2.5       # height at the nose (slips under the door)
R_BACK = 6.0     # edge rounding at the heel section
R_NOSE = 1.0     # edge rounding at the nose section
C = 0.70710678

def section(x, h, r):
    """Rounded rectangle (W x h) sitting on z=0, in the plane X=x."""
    w2 = W / 2.0 - r
    h2 = h / 2.0 - r
    return (
        cq.Workplane("YZ")
        .workplane(offset=x)
        .center(0, h / 2.0)
        .moveTo(-w2, -h / 2.0)
        .lineTo(w2, -h / 2.0)
        .threePointArc((w2 + C * r, -h2 - C * r), (W / 2.0, -h2))
        .lineTo(W / 2.0, h2)
        .threePointArc((w2 + C * r, h2 + C * r), (w2, h / 2.0))
        .lineTo(-w2, h / 2.0)
        .threePointArc((-w2 - C * r, h2 + C * r), (-W / 2.0, h2))
        .lineTo(-W / 2.0, -h2)
        .threePointArc((-w2 - C * r, -h2 - C * r), (-w2, -h / 2.0))
        .close()
        .wire()
    )

wedge = cq.Solid.makeLoft([section(0.0, NOSE, R_NOSE),
                           section(L, H, R_BACK)], False)
result = cq.Workplane(obj=wedge)

# ---------------- grip grooves in the sole ----------------
groove_r = 3.0
groove_depth = 2.2
for x in (18.0, 32.0, 46.0, 60.0, 74.0, 88.0, 102.0):
    cutter = (cq.Workplane("YZ")
              .workplane(offset=x)
              .center(0, groove_depth - groove_r)
              .cylinder(30.0, groove_r, centered=True)
              .rotate((0, 0, 0), (0, 1, 0), 90))  # axis along Y
    result = result.cut(cutter)

# ---------------- lanyard hole through the width ----------------
lanyard = (cq.Workplane("YZ")
           .workplane(offset=108.0)
           .center(0, 17.0)
           .circle(2.5)
           .extrude(W))          # along +X normal, then fix thickness
result = result.cut(lanyard)

result = result.clean()