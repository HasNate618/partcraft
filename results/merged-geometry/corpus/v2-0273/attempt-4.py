import cadquery as cq
import math


class CornerEdges(cq.selectors.Selector):
    """The 4 slanted vertical corner edges of a drafted prism."""

    def filter(self, objectList):
        return [e for e in objectList if e.geomType() == "LINE" and e.Length() < 20.0]


# ---------------- parameters ----------------
W, L, H = 200.0, 260.0, 15.0           # overall width (X), length (Y), height (Z)
T = 1.5                                 # wall + floor thickness
R = 8.0                                 # corner radius
DRAFT = 2.0                             # wall draft (deg)
LIP_D, LIP_T, LIP_R = 10.0, 3.0, 4.0    # front finger lip: projection, thickness, corner radius

d = H * math.tan(math.radians(DRAFT))   # 0.524 mm side shrink, top -> bottom

# ---------------- outer shell (open top, 2 deg drafted walls) ----------------
outer = (
    cq.Workplane("XY")
    .rect(W - 2 * d, L - 2 * d)
    .extrude(H, taper=-DRAFT)
    .edges(CornerEdges()).fillet(R)
)

# ---------------- inner cavity (1.5 mm walls, 1.5 mm floor) ----------------
sx = W - 2 * T - 2 * d * (H - T) / H    # cavity footprint at z = 0
sy = L - 2 * T - 2 * d * (H - T) / H
cavity = (
    cq.Workplane("XY")
    .rect(sx, sy)
    .extrude(H + 4, taper=-DRAFT)
    .translate((0, 0, T))
    .edges(CornerEdges()).fillet(R - T)
)

body = outer.cut(cavity)

# ---------------- 10 mm front finger lip, flush with the top rim ----------------
lip = (
    cq.Workplane("XY")
    .workplane(offset=H - LIP_T)
    .center(0, -(L / 2) - LIP_D / 2 + 0.25)   # back edge buried 0.5 mm into the wall
    .rect(W - 2 * R - 2, LIP_D + 0.5)
    .extrude(LIP_T)
    .edges("|Z").edges("<Y").fillet(LIP_R)
)

result = body.union(lip)