import cadquery as cq

W_PLATE = 44.0
T_PLATE = 7.0
H_PLATE = 58.0
W_ARM = 14.0

# ---------------- back plate (shield shaped, sits flat on the wall) ----------
# plane: local x = +X, local y = +Z, normal = -Y  -> extrude runs from y=7 back to y=0
pp = cq.Plane(origin=(0, T_PLATE, 0), xDir=(1, 0, 0), normal=(0, -1, 0))

plate = (
    cq.Workplane(pp)
    .moveTo(-17, 0)
    .lineTo(17, 0)
    .threePointArc((20.536, 1.464), (22, 5))      # bottom right R5
    .lineTo(22, 48)
    .threePointArc((19.071, 55.071), (12, 58))    # top right R10
    .lineTo(-12, 58)
    .threePointArc((-19.071, 55.071), (-22, 48))  # top left R10
    .lineTo(-22, 5)
    .threePointArc((-20.536, 1.464), (-17, 0))    # bottom left R5
    .close()
    .extrude(T_PLATE)
)
plate = plate.edges(">Y").fillet(1.2)   # soften front rim, back stays flat on wall

# ---------------- hook arm : profile in the YZ plane, 14 mm wide ------------
# local x = +Y (out from wall), local y = +Z (up), extrude along +X
ap = cq.Plane(origin=(-W_ARM / 2.0, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0))

arm = (
    cq.Workplane(ap)
    .moveTo(1, 40)                                        # buried in the plate
    .spline([(16, 41), (30, 43.5), (41, 48.5), (48.5, 56)])   # underside
    .threePointArc((53.5, 61), (49, 66))                  # rounded upturned tip
    .spline([(42, 59.5), (30, 55), (16, 52.5), (1, 52)])      # topside
    .close()
    .extrude(W_ARM)
)
arm = arm.edges(">X").chamfer(0.8)
arm = arm.edges("<X").chamfer(0.8)

body = plate.union(arm).val()

# ---------------- three countersunk wall-screw holes ------------------------
cutters = []
for x, z in [(14.5, 46.0), (-14.5, 46.0), (0.0, 12.0)]:
    cutters.append(
        cq.Solid.makeCylinder(2.2, 10.0, cq.Vector(x, -2.0, z), cq.Vector(0, 1, 0))
    )
    cutters.append(
        cq.Solid.makeCone(4.3, 2.2, 2.1, cq.Vector(x, T_PLATE, z), cq.Vector(0, -1, 0))
    )

body = body.cut(cq.Compound.makeCompound(cutters))
solids = body.Solids()
result = solids[0] if len(solids) == 1 else body