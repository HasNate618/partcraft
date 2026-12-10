import cadquery as cq

WALL = 2.5
TOP_Z = 150.0
TRANS_Z = 50.0
SQ = 140.0
CR = 4.0
SPOUT_D = 20.0
SPOUT_LEN = 50.0


def rounded_sq_wire(size, r, z):
    body = (
        cq.Workplane("XY")
        .rect(size, size)
        .extrude(1.0)
        .edges("|Z")
        .fillet(r)
    )
    w = body.faces(">Z").val().outerWire()
    return w.translate(cq.Vector(0, 0, z - 1.0))


def flare(size, corner_r, circ_r):
    top = rounded_sq_wire(size, corner_r, TOP_Z)
    bot = cq.Wire.makeCircle(circ_r, cq.Vector(0, 0, TRANS_Z), cq.Vector(0, 0, 1))
    return cq.Workplane("XY").add(cq.Solid.makeLoft([bot, top]))


outer = flare(SQ, CR, SPOUT_D / 2.0).union(
    cq.Workplane("XY").circle(SPOUT_D / 2.0).extrude(SPOUT_LEN)
)

inner = flare(SQ - 2.0 * WALL, CR - WALL, SPOUT_D / 2.0 - WALL).union(
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .circle(SPOUT_D / 2.0 - WALL)
    .extrude(SPOUT_LEN + 2.0)
)

result = outer.cut(inner)