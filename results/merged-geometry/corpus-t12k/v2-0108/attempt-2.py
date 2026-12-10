import cadquery as cq

# ------------------------------------------------------------------
# Strap-mounted key clip
#   Strap assumed: 25 mm wide x 3 mm thick (bag / backpack strap)
#   Profile is drawn in XY (u = across the strap, v = strap thickness
#   direction) and extruded along Z (the strap direction), so the whole
#   part is a prism that prints standing on the build plate with no
#   supports and a vertical keyring hole.
# ------------------------------------------------------------------

L = 16.0          # length along the strap

prof = (cq.Workplane("XY")
        .moveTo(-22.0, -4.2)
        .lineTo(13.0, -4.2)
        .threePointArc((13.7071, -3.9071), (14.0, -3.2))
        .lineTo(14.0, -2.1)          # front face
        .lineTo(13.4, -1.2)          # entry ramp into the snap mouth
        .lineTo(11.0, -1.2)          # snap lip (mouth gap 2.4 mm)
        .lineTo(11.0, -1.7)          # barb step out into the pocket
        .lineTo(-12.7, -1.7)         # pocket floor (3.4 mm tall)
        .lineTo(-12.7, 1.7)          # back wall
        .lineTo(11.0, 1.7)           # pocket ceiling
        .lineTo(11.0, 1.2)           # barb step
        .lineTo(13.4, 1.2)           # snap lip
        .lineTo(14.0, 2.1)           # entry ramp
        .lineTo(14.0, 3.2)           # front face
        .threePointArc((13.7071, 3.9071), (13.0, 4.2))
        .lineTo(-22.0, 4.2)
        .threePointArc((-24.1213, 3.3213), (-25.0, 1.2))
        .lineTo(-25.0, -1.2)
        .threePointArc((-24.1213, -3.3213), (-22.0, -4.2))
        .close()
        .extrude(L))

# keyring hole, vertical (along Z)
keyhole = (cq.Workplane("XY").center(-20.0, 0.0)
           .circle(2.75).extrude(L + 2.0).translate((0, 0, -1.0)))

# countersunk lead-ins on both faces of the hole
cs1 = cq.Workplane(obj=cq.Solid.makeCone(3.8, 2.75, 1.3,
                                         cq.Vector(-20.0, 0.0, -0.05),
                                         cq.Vector(0, 0, 1)))
cs2 = cq.Workplane(obj=cq.Solid.makeCone(2.75, 3.8, 1.3,
                                         cq.Vector(-20.0, 0.0, L - 1.25),
                                         cq.Vector(0, 0, 1)))

body = prof.cut(keyhole).cut(cs1).cut(cs2)

# small grip ribs on both faces of the strap pocket (0.2 mm proud)
for v0, v1 in ((-1.7, -1.5), (1.5, 1.7)):
    for u0 in (-6.6, 1.4):
        rib = (cq.Workplane("XY")
               .moveTo(u0, v0).lineTo(u0 + 1.2, v0)
               .lineTo(u0 + 1.2, v1).lineTo(u0, v1)
               .close().extrude(L))
        body = body.union(rib)

result = body