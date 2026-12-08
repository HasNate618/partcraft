import cadquery as cq

# Split shaft collar for an 8 mm smooth rod, clamping an idler pulley.
# Sensible everyday dimensions chosen for an M5 clamp bolt:
#   bore 8 mm, OD 24 mm, width 14 mm, 3 mm split slot,
#   radial ear with M5 clearance hole, counterbored head side,
#   hex-nut pocket on the other side.

bore_d   = 8.0    # rod diameter
od       = 24.0   # collar outer diameter
width    = 14.0   # collar width (along rod axis)
slit_w   = 3.0    # split slot width
bolt_d   = 5.5    # M5 clearance hole
cb_d     = 10.0   # socket-head counterbore diameter
cb_depth = 5.0    # counterbore depth
ear_x0   = 10.0   # ear starts inside the body wall
ear_x1   = 23.5   # ear outer face (keeps >=2 mm wall behind counterbore)
ear_w    = 16.0   # ear width across the bolt
bolt_x   = 16.5   # bolt axis distance from bore center
bolt_z   = width / 2.0

# Main body with chamfered rim edges
body = cq.Workplane("XY").circle(od / 2.0).extrude(width)
body = body.edges("%CIRCLE").chamfer(0.8)

# Clamp ear (block straddling the split)
ear = (cq.Workplane("XY")
       .box(ear_x1 - ear_x0, ear_w, width, centered=(False, True, False))
       .translate((ear_x0, 0, 0)))

collar = body.union(ear)

# Bore through the whole collar
collar = collar.cut(cq.Workplane("XY").circle(bore_d / 2.0).extrude(width))

# Split slot: radial cut from bore out through the ear
collar = collar.cut(
    cq.Workplane("XY")
    .box(ear_x1 + 2.0, slit_w, width + 2.0, centered=(False, True, False))
    .translate((0, 0, -1.0))
)

# M5 bolt clearance hole across the slot
bolt = cq.Solid.makeCylinder(bolt_d / 2.0, ear_w + 4.0,
                             cq.Vector(bolt_x, -ear_w / 2.0 - 2.0, bolt_z),
                             cq.Vector(0, 1, 0))
collar = collar.cut(bolt)

# Counterbore for socket-head cap screw (on +Y face)
cb = cq.Solid.makeCylinder(cb_d / 2.0, cb_depth + 2.0,
                           cq.Vector(bolt_x, ear_w / 2.0 - cb_depth, bolt_z),
                           cq.Vector(0, 1, 0))
collar = collar.cut(cb)

# Hex-nut pocket (M5 nut, 8.3 mm across flats) on -Y face, 4.5 mm deep
nut = (cq.Workplane("XZ")
       .polygon(6, 8.3 / 0.8660254)   # circumscribed diameter for 8.3 AF
       .extrude(4.5)
       .translate((bolt_x, -ear_w / 2.0 + 4.5, bolt_z)))
collar = collar.cut(nut)

# Light chamfer on the bore edges (arcs after the slot cut); skip if it fails
try:
    bore_edges = [e for e in collar.edges().vals()
                  if e.geomType() == "CIRCLE"
                  and abs(e.radius() - bore_d / 2.0) < 1e-6]
    collar = collar.newObject(bore_edges).chamfer(0.5)
except Exception:
    pass

result = collar