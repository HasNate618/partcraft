import cadquery as cq


class SlopedEdges(cq.selectors.Selector):
    """edges running up/down the slope (both X and Z direction components)"""

    def filter(self, objectList):
        out = []
        for e in objectList:
            d = e.tangentAt(0.5)
            if abs(d.x) > 0.1 and abs(d.z) > 0.1:
                out.append(e)
        return out


class BackVerticalEdges(cq.selectors.Selector):
    """vertical edges on the back face (x = 0)"""

    def filter(self, objectList):
        out = []
        for e in objectList:
            d = e.tangentAt(0.5)
            c = e.Center()
            if abs(d.z) > 0.95 and abs(c.x) < 1.0:
                out.append(e)
        return out


L = 95.0      # length
W = 40.0      # width
H = 30.0      # height at thick (back) end
T = 3.0       # thickness at thin (front) end

# ---------- wedge body ----------
profile = (
    cq.Workplane("XZ")
    .polyline([(0.0, 0.0), (L, 0.0), (L, T), (0.0, H)])
    .close()
)
body = profile.extrude(W)
bb = body.val().BoundingBox()
body = body.translate((0.0, -(bb.ymin + bb.ymax) / 2.0, 0.0))

# soften the two sloping long edges
body = body.edges(SlopedEdges()).fillet(2.0)

# round the two vertical back corners
body = body.edges(BackVerticalEdges()).fillet(4.0)

# ---------- rubber grip groove in the base ----------
groove = (
    cq.Workplane("XY")
    .workplane(offset=-2.0)
    .center(51.0, 0.0)
    .rect(12.0, W + 20.0)
    .extrude(8.0)      # z = -2 .. +6
)
body = body.cut(groove)

# ---------- finger hole through the back ----------
finger = (
    cq.Workplane("YZ")
    .workplane(offset=-5.0)
    .center(0.0, 12.0)
    .circle(5.0)
    .extrude(35.0)     # x = -5 .. 30
)
body = body.cut(finger)
ball = cq.Workplane("XY").newObject([cq.Solid.makeSphere(5.0, cq.Vector(30.0, 0.0, 12.0))])
body = body.cut(ball)

result = body