import cadquery as cq

# ---------------- side profile (XZ plane, local u=X, v=Z) ----------------
# hairpin clip: lower jaw (prong 1) z=0..2.5, upper jaw (prong 2) z=5.5..8 at the
# back, tapering forward to a 0.5 mm pinch gap; 10 mm thumb tab rising at the front.
side = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(86.0, 0.0)                     # lower jaw underside
    .threePointArc((90.0, 4.0), (86.0, 8.0))  # 180 deg flexible spine
    .lineTo(10.0, 5.5)                     # upper jaw top, sloping down to the tip
    .lineTo(0.0, 8.0)                      # thumb tab top
    .lineTo(0.0, 5.5)                      # tab end face
    .lineTo(10.0, 3.0)                     # tab underside -> prong tip
    .lineTo(86.0, 5.5)                     # upper jaw underside (0.5 mm gap at tip)
    .threePointArc((84.5, 4.0), (86.0, 2.5))  # inner spine
    .lineTo(0.0, 2.5)                      # lower jaw top
    .close()
)
body = side.extrude(25.0).translate((0, 25.0, 0))   # y = 0..25

# ---------------- plan footprint: 25 wide body -> 15 wide prongs, 12 wide hinge --
plan = (
    cq.Workplane("XY")
    .moveTo(0.0, 5.0)
    .lineTo(0.0, 20.0)
    .lineTo(10.0, 20.0)
    .lineTo(35.0, 25.0)     # taper out to full 25 mm width
    .lineTo(62.0, 25.0)
    .lineTo(86.0, 18.5)     # taper down to the 12 mm wide spring hinge
    .lineTo(90.0, 18.5)
    .lineTo(90.0, 6.5)
    .lineTo(86.0, 6.5)
    .lineTo(62.0, 0.0)
    .lineTo(35.0, 0.0)
    .lineTo(10.0, 5.0)
    .close()
    .extrude(9.0)
    .translate((0, 0, -0.5))
)
body = body.intersect(plan)

# ---------------- 10 mm wide thumb tab (front 10 mm, upper jaw only) ------------
cut_l = cq.Workplane("XY").box(11.0, 8.5, 6.3).translate((4.5, 3.25, 5.85))
cut_r = cq.Workplane("XY").box(11.0, 8.5, 6.3).translate((4.5, 21.75, 5.85))
body = body.cut(cut_l).cut(cut_r)

result = body