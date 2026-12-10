import cadquery as cq

WALL = 2.5
TOP_Z = 150.0
TRANS_Z = 50.0
SQ = 140.0
CR = 4.0
SPOUT_D = 20.0
SPOUT_LEN = 50.0


def flared(size, corner_r, circ_r):
    # rounded-square profile at the top, circle at the transition height
    return (
        cq.Workplane("XY")
        .workplane(offset=TOP_Z)
        .rect(size, size).vertices().fillet(corner_r)
        .workplane(offset=-(TOP_Z - TRANS_Z))
        .circle(circ_r)
        .loft()
    )


outer = flared(SQ, CR, SPOUT_D / 2.0).union(
    cq.Workplane("XY").circle(SPOUT_D / 2.0).extrude(SPOUT_LEN)
)

inner = flared(SQ - 2.0 * WALL, CR - WALL, SPOUT_D / 2.0 - WALL).union(
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .circle(SPOUT_D / 2.0 - WALL)
    .extrude(SPOUT_LEN + 2.0)
)

result = outer.cut(inner)