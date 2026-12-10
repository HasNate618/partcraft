import cadquery as cq

# ---------------- side profile (XZ plane: local u=X, v=Z) ----------------
# Hairpin page-holder clip:
#   lower jaw (prong 1)   z = 0 .. 2.5
#   upper jaw (prong 2)   z = 5.5 .. 8 at the spine, sloping down to a 0.5 mm
#                         pinch gap at the front tip
#   180 deg flexible spine at the back
#   10 mm thumb tab rising at the very front of the upper jaw
side = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(86.0, 0.0)                        # lower jaw underside
    .threePointArc((90.0, 4.0), (86.0, 8.0))  # flexible 180 deg spine
    .lineTo(10.0, 5.5)                        # upper jaw top
    .lineTo(0.0, 8.0)                         # thumb tab top
    .lineTo(0.0, 5.5)                         # tab end face
    .lineTo(10.0, 3.0)                        # tab underside -> prong tip
    .lineTo(86.0, 5.5)                        # upper jaw underside (0.5 mm gap)
    .threePointArc((84.5, 4.0), (86.0, 2.5))  # inner spine
    .lineTo(0.0, 2.5)                         # lower jaw top
    .close()
)
body = side.extrude(25.0).translate((0, 25.0, 0))   # y = 0 .. 25

# ---------------- plan footprint ----------------
# 25 mm wide body, tapering to two 15 mm wide prongs at the front and to a
# 12 mm wide spring hinge at the back.  Front/rear planes pushed 1 mm clear of
# the part so no boolean faces are coincident.
plan = (
    cq.Workplane("XY")
    .moveTo(-1.0, 5.0)
    .lineTo(-1.0, 20.0)
    .lineTo(4.0, 20.0)
    .lineTo(35.0, 25.0)      # taper out to the full 25 mm width
    .lineTo(62.0, 25.0)
    .lineTo(86.0, 18.5)      # taper down to the 12 mm wide hinge
    .lineTo(91.0, 18.5)
    .lineTo(91.0, 6.5)
    .lineTo(86.0, 6.5)
    .lineTo(62.0, 0.0)
    .lineTo(35.0, 0.0)
    .lineTo(4.0, 5.0)
    .close()
    .extrude(9.0)
    .translate((0, 0, -0.5))
)
body = body.intersect(plan)

# ---------------- 10 mm wide thumb tab ----------------
cut_l = cq.Workplane("XY").box(11.4, 8.5, 6.3).translate((4.7, 3.25, 5.85))
cut_r = cq.Workplane("XY").box(11.4, 8.5, 6.3).translate((4.7, 21.75, 5.85))
body = body.cut(cut_l).cut(cut_r).clean()

result = body