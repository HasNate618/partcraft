import cadquery as cq

# Split shaft collar: bore 25 mm, OD 40 mm, width 20 mm
bore_r = 12.5
od_r = 20.0
width = 20.0
slot_w = 3.0
ear_len = 14.0    # radial protrusion of clamp ear beyond the OD
ear_thk = 12.0    # tangential thickness of ear (chosen, straddles the slot)
hole_d = 5.5      # clamp cross hole
cb_d = 9.0        # counterbore diameter
cb_depth = 4.0    # counterbore depth

# Collar tube
res = cq.Workplane("XY").circle(od_r).extrude(width).faces(">Z").workplane().hole(bore_r * 2)

# Chamfer both bore edges 1 mm (done before the slot splits the bore circles)
bore_edges = [e for e in res.edges().vals()
              if e.geomType() == "CIRCLE" and abs(e.radius() - bore_r) < 1e-6]
res = res.newObject(bore_edges).chamfer(1.0)

# Clamp ear: 14 mm proud of the OD, full 20 mm width, centered on the slot plane
ear = (cq.Workplane("XY")
       .box(ear_len + 6, ear_thk, width, centered=(False, True, False))
       .translate((od_r - 6, 0, 0)))
res = res.union(ear)

# 3 mm slitting slot through one side (collar wall and ear)
slot = (cq.Workplane("XY")
        .box(od_r + ear_len + 5, slot_w, width + 2, centered=(False, True, False))
        .translate((0, 0, -1)))
res = res.cut(slot)

# 5.5 mm cross hole through the ear, perpendicular to the slot
hole_x = od_r + ear_len / 2.0  # 27 mm from axis
res = res.cut(cq.Solid.makeCylinder(hole_d / 2, ear_thk + 2,
                                    cq.Vector(hole_x, -ear_thk / 2 - 1, width / 2),
                                    cq.Vector(0, 1, 0)))
# 9 mm counterbore, 4 mm deep, from the front face of the ear
res = res.cut(cq.Solid.makeCylinder(cb_d / 2, cb_depth,
                                    cq.Vector(hole_x, -ear_thk / 2, width / 2),
                                    cq.Vector(0, 1, 0)))

result = res