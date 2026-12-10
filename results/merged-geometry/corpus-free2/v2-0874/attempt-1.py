import cadquery as cq

# ================= table-edge clamp bracket =================
# Coordinates: table edge plane at x=0, table body x>0, outside x<0.
# Top plate rests on the table top (z=0..9); bottom plate under the table
# (z=-40..-28) -> 28 mm jaw gap for a ~25 mm table top.

# ---------------- C-clamp body : profile in XZ, extruded across Y ----------------
c_profile = [
    (-35, -40), (80, -40), (80, -28), (-20, -28),
    (-20, 0), (80, 0), (80, 9), (-35, 9),
]

body = (
    cq.Workplane("XZ")
    .polyline(c_profile)
    .close()
    .extrude(25, both=True)          # y = -25 .. +25  (50 mm wide)
)

# ---------------- vertical post (28 x 28, flush with outer face) ----------------
post = (
    cq.Workplane("XZ")
    .moveTo(-35, 8).lineTo(-7, 8).lineTo(-7, 119).lineTo(-35, 119)
    .close()
    .extrude(14, both=True)          # y = -14 .. +14
)

# ---------------- stiffening gusset (buried in plate and post) ----------------
gusset = (
    cq.Workplane("XZ")
    .moveTo(-20, 4).lineTo(18, 4).lineTo(-20, 60)
    .close()
    .extrude(14, both=True)
)

part = body.union(post).union(gusset)

# ---------------- vertical rod socket in the post ----------------
socket = (
    cq.Workplane("XY").workplane(offset=66)
    .moveTo(-21, 0).circle(4.1).extrude(60)      # z = 66 .. 126 (overshoot)
)
part = part.cut(socket)

# ---------------- clamp screw : through hole + hex nut trap ----------------
screw_hole = (
    cq.Workplane("XY").workplane(offset=-41)
    .moveTo(45, 0).circle(4.25).extrude(14)      # 8.5 mm through hole
)
part = part.cut(screw_hole)

nut_pocket = (
    cq.Workplane("XY").workplane(offset=-36)
    .moveTo(45, 0).polygon(6, 15.25).extrude(9)  # 13.2 A/F hex, 7 mm deep
)
part = part.cut(nut_pocket)

# ---------------- pinch screw hole through the post / socket ----------------
pinch = (
    cq.Workplane("XZ").moveTo(-21, 95).circle(2.3).extrude(16, both=True)
)
part = part.cut(pinch)

result = part