import cadquery as cq

# ---------- dimensions (mm) ----------
AF     = 5.5      # hex width across flats (standard M3 hex standoff size)
LENGTH = 6.0      # lift height: board clearance above the base
HOLE_D = 3.4      # M3 clearance through hole
CIRCUM = AF / (3 ** 0.5)            # hex circumradius = 3.175

TOP_LEAD_D, TOP_LEAD_H = 4.6, 0.5   # top countersink (PCB side)
BOT_LEAD_D, BOT_LEAD_H = 4.4, 0.7   # bottom lead-in (base side, self supporting)

# hex prism body
body = cq.Workplane("XY").polygon(6, 2 * CIRCUM).extrude(LENGTH)

# through hole for the M3 screw
body = body.cut(cq.Workplane("XY").circle(HOLE_D / 2).extrude(LENGTH))

# countersink / lead-in cones at both ends of the bore
cutters = (
    cq.Workplane("XY")
    .add(cq.Solid.makeCone(BOT_LEAD_D / 2, HOLE_D / 2, BOT_LEAD_H,
                           cq.Vector(0, 0, 0), cq.Vector(0, 0, 1)))
    .add(cq.Solid.makeCone(HOLE_D / 2, TOP_LEAD_D / 2, TOP_LEAD_H,
                           cq.Vector(0, 0, LENGTH - TOP_LEAD_H), cq.Vector(0, 0, 1)))
)
body = body.cut(cutters)

# light break-edge chamfer on the outer hex ends
body = body.faces(">Z").edges("%LINE").chamfer(0.3)
body = body.faces("<Z").edges("%LINE").chamfer(0.3)

result = body