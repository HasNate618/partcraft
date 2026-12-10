import cadquery as cq

# ---------------- dimensions (mm) ----------------
OD       = 150.0     # outer diameter
H        = 35.0      # overall height
RIM      = 3.0       # side wall / rim thickness
FLOOR    = 2.0       # floor thickness
DIV      = 2.0       # radial divider thickness
BOSS_D   = 14.0      # centre boss diameter

Ro = OD / 2.0
Ri = Ro - RIM        # inner radius

# -------- selector for a circular edge of given radius at a given height --------
class CircleEdge(cq.selectors.Selector):
    def __init__(self, radius, z):
        super().__init__()
        self.radius = radius
        self.z = z

    def filter(self, objectList):
        out = []
        for o in objectList:
            bb = o.BoundingBox()
            r = max(bb.xlen, bb.ylen) / 2.0
            zc = (bb.zmin + bb.zmax) / 2.0
            if abs(r - self.radius) < 0.6 and abs(zc - self.z) < 0.6:
                out.append(o)
        return out


# ---------------- outer shell with integral floor ----------------
tray = (
    cq.Workplane("XY")
    .circle(Ro)
    .extrude(H)
    .faces(">Z").workplane()
    .circle(Ri)
    .cutBlind(-(H - FLOOR))
)

# rounded outer rim lip and generous floor-to-wall fillet
tray = tray.edges(CircleEdge(Ro, H)).fillet(2.0)
tray = tray.edges(CircleEdge(Ri, FLOOR)).fillet(3.0)

# ---------------- centre boss (ties all dividers together) ----------------
boss = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR - 1.0)
    .circle(BOSS_D / 2.0)
    .extrude(H - FLOOR + 1.0)
)

# ---------------- radial dividers: 2 crossing walls -> 4 equal sectors ----------------
def divider(angle):
    return (
        cq.Workplane("XY")
        .workplane(offset=FLOOR - 1.0)
        .rect(2.0 * (Ri + 1.0), DIV)      # runs from centre out into the wall
        .extrude(H - FLOOR + 1.0)
        .rotate((0, 0, 0), (0, 0, 1), angle)
    )

result = tray.union(boss)
for a in (0.0, 90.0):
    result = result.union(divider(a))

# soften every remaining top edge (rim inner lip, divider tops, boss crown)
class TopEdge(cq.selectors.Selector):
    def __init__(self, z):
        super().__init__()
        self.z = z

    def filter(self, objectList):
        out = []
        for o in objectList:
            bb = o.BoundingBox()
            if bb.zmax > self.z - 0.6 and bb.zmin > self.z - 0.6:
                out.append(o)
        return out


result = result.edges(TopEdge(H)).chamfer(0.5)

result = result.clean()