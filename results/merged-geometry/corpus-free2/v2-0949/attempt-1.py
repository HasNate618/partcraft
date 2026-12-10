import cadquery as cq

# ---------------- parameters (mm) ----------------
tube_od  = 25.0          # tube this bracket is sized for
bore_d   = 25.4          # bore = tube + 0.4 clearance
clamp_r  = 20.0          # clamp ring outer radius
ring_h   = 34.0          # clamp ring height
plate_x, plate_y, plate_t = 68.0, 52.0, 6.0
slit_w   = 2.0
bolt_d   = 4.5           # M4 clearance
bolt_x, bolt_z = 23.0, 33.0

# ---------------- base mounting plate ----------------
body = (cq.Workplane("XY")
        .rect(plate_x, plate_y)
        .extrude(plate_t)
        .edges("|Z").fillet(8.0))

# ---------------- clamp ring ----------------
body = body.union(cq.Workplane("XY").workplane(offset=plate_t)
                  .circle(clamp_r).extrude(ring_h))

# ---------------- bolt ears (45 deg self-supporting underside) ----------------
# profile drawn in the XZ plane: gusset rises from the ring to the bolt pad
pts = [(16.0, 20.0), (18.0, 20.0), (28.0, 30.0), (28.0, 40.0), (16.0, 40.0)]
ear = (cq.Workplane(cq.Plane(origin=(0.0, 8.5, 0.0),
                             xDir=(1.0, 0.0, 0.0),
                             normal=(0.0, -1.0, 0.0)))
       .polyline(pts).close()
       .extrude(7.6))                     # Y 8.5 -> 0.9 (overlaps slit, trimmed later)
ears = ear.union(ear.mirror("XZ"))
body = body.union(ears)

# ---------------- tube bore (through plate and ring) ----------------
body = body.cut(cq.Workplane("XY").add(
    cq.Solid.makeCylinder(bore_d/2.0, 60.0,
                          cq.Vector(0, 0, -10.0), cq.Vector(0, 0, 1))))

# ---------------- clamping slit, +X side, full ring height ----------------
slit = (cq.Workplane("XY").center(12.0, 0.0)
        .rect(24.0, slit_w).extrude(ring_h + 2.0)
        .translate((0, 0, plate_t)))
body = body.cut(slit)

# ---------------- clamp bolt hole across the slit (along Y) ----------------
body = body.cut(cq.Workplane("XY").add(
    cq.Solid.makeCylinder(bolt_d/2.0, 30.0,
                          cq.Vector(bolt_x, -15.0, bolt_z), cq.Vector(0, 1, 0))))

# ---------------- mounting screw holes (4x M4 + counterbores) ----------------
for sx, sy in [(24, 17), (24, -17), (-24, 17), (-24, -17)]:
    body = body.cut(cq.Workplane("XY").add(
        cq.Solid.makeCylinder(2.25, 10.0,
                              cq.Vector(sx, sy, -2.0), cq.Vector(0, 0, 1))))
    body = body.cut(cq.Workplane("XY").add(
        cq.Solid.makeCylinder(4.25, 4.0,
                              cq.Vector(sx, sy, 3.0), cq.Vector(0, 0, 1))))

result = body