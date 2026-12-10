import cadquery as cq

# ---- parameters (mm) ----
W        = 50.0   # width of both legs
LEG      = 70.0   # leg length
T        = 6.0    # leg thickness
GUS_T    = 4.0    # gusset thickness
GUS_L    = 30.0   # gusset leg length measured along each inner face
D_HOLE   = 5.5    # clearance holes (M5)
HOLE_POS = (45.0, 60.0)  # distance from the outer corner along each leg
PAD      = 12.0   # length of the flat printing pad

# ---- L core, built in a local frame: Y along leg A, Z along leg B,
#      outer (convex) corner at the origin, extruded across the width (X) ----
core = (cq.Workplane("YZ")
        .moveTo(0, 0)
        .lineTo(LEG, 0)
        .lineTo(LEG, T)
        .lineTo(T, T)
        .lineTo(T, LEG)
        .lineTo(0, LEG)
        .close()
        .extrude(W))

# ---- 4 mm gusset in the internal corner, centred across the width ----
gusset = (cq.Workplane("YZ")
          .moveTo(T, T)
          .lineTo(T + GUS_L, T)
          .lineTo(T, T + GUS_L)
          .close()
          .extrude(GUS_T)
          .translate(((W - GUS_T) / 2.0, 0, 0)))

body = core.union(gusset)

# ---- four 5.5 mm through holes, two per leg, on the leg centrelines ----
for d in HOLE_POS:
    body = body.cut(cq.Workplane(obj=cq.Solid.makeCylinder(
        D_HOLE / 2.0, T + 6.0, cq.Vector(W / 2.0, d, -3.0), cq.Vector(0, 0, 1))))
    body = body.cut(cq.Workplane(obj=cq.Solid.makeCylinder(
        D_HOLE / 2.0, T + 6.0, cq.Vector(W / 2.0, -3.0, d), cq.Vector(0, 1, 0))))

# ---- tilt 45 deg: both legs end up at 45 deg to the build plate, V opening up ----
body = body.rotate((0, 0, 0), (1, 0, 0), 45.0)

# ---- truncate the sharp bottom vertex -> flat base pad (45 deg faces => 2*6 = 12 mm) ----
cut_z = PAD / 2.0
body = body.cut(cq.Workplane("XY").workplane(offset=cut_z - 5.0).box(300, 300, 10))

# ---- centre in X and sit the pad on Z = 0 ----
body = body.translate((-W / 2.0, 0, -cut_z))

result = body