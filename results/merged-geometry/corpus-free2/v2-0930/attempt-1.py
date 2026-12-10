import cadquery as cq

# ---------- back plate : 70 x 40 x 8 ----------
plate = cq.Workplane("XY").box(70, 40, 8, centered=(True, True, False))
plate = plate.edges("|Z").fillet(4)
plate = (
    plate.faces(">Z").workplane()
    .pushPoints([(25, 12), (25, -12), (-25, 12), (-25, -12)])
    .hole(4)          # four 4 mm mounting holes
)

# ---------- 6 mm standoff : self-supporting cone under the wheel ----------
cone = cq.Workplane("XY").add(
    cq.Solid.makeCone(12.4, 18.6, 7.0, cq.Vector(0, 0, 7.2), cq.Vector(0, 0, 1))
)

# ---------- 40 mm wheel with a single V groove ----------
# (radius, z) profile, wheel body from z = 14 to 22  (6 mm standoff + plate 8)
profile = [
    (0, 14), (19.5, 14), (20, 14.5), (20, 15.5),     # underside + lower land
    (17, 18),                                        # V groove, 3 mm deep
    (20, 20.5), (20, 21.5), (19.5, 22), (0, 22),     # upper land + top face
]
wheel = (
    cq.Workplane("XZ").polyline(profile).close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

body = plate.union(cone).union(wheel)

# ---------- 6 mm axle bore through plate, hub and wheel ----------
body = body.cut(cq.Workplane("XY").workplane(offset=-1).circle(3).extrude(24))

result = body