import cadquery as cq
import math

class CircEdge(cq.selectors.Selector):
    """Selects full circular edges of a given radius at a given height."""

    def __init__(self, radius, z, tol=0.05):
        super().__init__()
        self.radius = radius
        self.z = z
        self.tol = tol

    def filter(self, objectlist):
        out = []
        for o in objectlist:
            if o.geomType().upper() != "CIRCLE":
                continue
            c = o.Center()
            r = o.Length() / (2.0 * math.pi)
            if abs(c.z - self.z) < self.tol and abs(r - self.radius) < self.tol:
                out.append(o)
        return out


def tube(r_out, r_in, z0, h):
    """Annular / cylindrical tool body from z0 upward by h."""
    return (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .circle(r_out)
        .extrude(h)
        .cut(cq.Workplane("XY").workplane(offset=z0).circle(r_in).extrude(h))
    )


# --- outer body: dish blank, R48 x 20 tall ---
body = cq.Workplane("XY").circle(48).extrude(20)

# round the bottom contact edge (R4) so it sits nicely on a dresser
body = body.edges(CircEdge(48, 0)).fillet(4)

# --- annular coin channel (r 20..45) and centre well (r 17) down to floor z=3 ---
body = body.cut(tube(45, 20, 3, 22))
body = body.cut(cq.Workplane("XY").workplane(offset=3).circle(17).extrude(22))

# --- lower the ring divider to z=17 ---
body = body.cut(tube(20, 17, 17, 8))

# --- soften the working edges ---
body = body.edges(CircEdge(45, 3)).fillet(2.5)   # channel floor / outer wall
body = body.edges(CircEdge(20, 3)).fillet(2.0)   # channel floor / divider
body = body.edges(CircEdge(17, 3)).fillet(2.0)   # well floor / divider
body = body.edges(CircEdge(48, 20)).fillet(1.4)  # outer rim
body = body.edges(CircEdge(45, 20)).fillet(1.4)  # inner rim
body = body.edges(CircEdge(20, 17)).fillet(1.4)  # divider top, outer
body = body.edges(CircEdge(17, 17)).fillet(1.4)  # divider top, inner

result = body