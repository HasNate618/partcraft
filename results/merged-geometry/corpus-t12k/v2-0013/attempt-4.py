import cadquery as cq

RIM_R = 1.5

# ---------------- backplate ----------------
plate = (
    cq.Workplane("ZX")
    .circle(27.5)
    .extrude(4.0)
    .edges()
    .fillet(RIM_R)
)

# decorative concentric groove on the front face
groove = (
    cq.Workplane("ZX", origin=(0, 3.2, 0))
    .circle(24.1)
    .circle(22.9)
    .extrude(0.8)
)

# two M3.5 screw holes, above and below the hook
holes = (
    cq.Workplane("ZX", origin=(0, -1.0, 0))
    .pushPoints([(18.5, 0), (-18.5, 0)])
    .circle(1.75)
    .extrude(6.0)
)

base = plate.cut(groove).cut(holes)

# ---------------- hook arm (8 mm dia. bar) ----------------
path = (
    cq.Workplane("YZ")
    .moveTo(2.0, 0.0)          # start buried inside the plate
    .lineTo(35.0, 0.0)         # straight arm, projects from the wall
    .threePointArc((39.243, 1.757), (41.0, 6.0))   # 90 deg bend, R6
    .lineTo(41.0, 8.0)         # upturned tip
)

profile = cq.Workplane("ZX", origin=(0, 2.0, 0)).circle(4.0)   # 8 mm thick body
hook = profile.sweep(path, makeSolid=True)

# rounded tip cap
tip = cq.Solid.makeSphere(4.0, pnt=cq.Vector(0, 41.0, 8.0))

# ---------------- root fillet ring (bar -> plate) ----------------
R = 2.5
ring_prof = (
    cq.Workplane("YZ")
    .moveTo(3.5, 4.0 + R)
    .lineTo(4.0, 4.0 + R)
    .threePointArc((4.0 + R - 0.7071 * R, 4.0 + R - 0.7071 * R), (4.0 + R, 4.0))
    .lineTo(4.0 + R, 3.5)
    .lineTo(3.5, 3.5)
    .close()
)
root_fillet = ring_prof.revolve(360, (0, 0, 0), (0, 1, 0))
result = root_fillet