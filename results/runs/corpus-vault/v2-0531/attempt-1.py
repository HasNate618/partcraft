import cadquery as cq
import math
from cadquery import selectors

# ---------------- parameters (mm) ----------------
W         = 120.0    # stand width (X)
D         = 90.0     # base depth (Y)
BASE_H    = 16.0     # base thickness (Z)
WALL      = 2.5      # shell wall thickness
LIP_H     = 15.0     # front lip height above the base top
LIP_T     = 8.0      # front lip thickness
PANEL_T   = 8.0      # back panel thickness
ANG       = 75.0     # back panel angle from the horizontal
PANEL_LEN = 145.0    # panel length measured along its face
TAB_T     = 9.0      # assumed tablet thickness (for the fit)

a  = math.radians(ANG)
ca, sa = math.cos(a), math.sin(a)
ta = 1.0 / math.tan(a)                    # horizontal run per unit height

# Y where the tablet back plane meets the base top (1.2 mm clearance at the lip)
Y_BACK = LIP_T + TAB_T / sa + 1.2

def box(l, w, h, x, y, z):
    return cq.Workplane("XY").box(l, w, h, centered=False).translate((x, y, z))

# ---------------- base: 2.5 mm shell, open bottom, ribbed ----------------
base   = box(W, D, BASE_H, 0, 0, 0)
cavity = box(W - 2*WALL, D - 2*WALL, BASE_H - WALL + 1.0, WALL, WALL, -1.0)

bays = (W - 2*WALL - 3*WALL) / 4.0
ribs = box(W - 2*WALL, WALL, BASE_H - WALL, WALL, D/2 - WALL/2, 0)
for i in range(3):
    xc = WALL + (bays + WALL) * i + bays + WALL/2.0
    ribs = ribs.union(box(WALL, D - 2*WALL, BASE_H - WALL, xc - WALL/2.0, WALL, 0))

base = base.cut(cavity).union(ribs)

# ---------------- back panel, 8 mm, leaning 75 deg from horizontal ----------------
P5 = (Y_BACK - ta*BASE_H, 0.0)                                  # front face at bed
P2 = (Y_BACK + PANEL_LEN*ca, BASE_H + PANEL_LEN*sa)             # top front
P3 = (P2[0] + PANEL_T*sa, P2[1] - PANEL_T*ca)                   # top rear
P4 = (Y_BACK + PANEL_T*sa - ta*(BASE_H - PANEL_T*ca), 0.0)      # rear face at bed

panel = cq.Workplane("YZ").polyline([P5, P2, P3, P4]).close().extrude(W)

# ---------------- front lip ----------------
lip = box(W, LIP_T, LIP_H, 0, 0, BASE_H)

# ---------------- join ----------------
result = base.union(panel).union(lip)

# ---------------- soften the joints and edges ----------------
# panel front face into base top
result = result.edges(selectors.BoxSelector((-1, Y_BACK-0.6, BASE_H-0.6),
                                            (W+1, Y_BACK+0.6, BASE_H+0.6))).fillet(3.0)
# lip rear face into base top
result = result.edges(selectors.BoxSelector((-1, LIP_T-0.6, BASE_H-0.6),
                                            (W+1, LIP_T+0.6, BASE_H+0.6))).fillet(2.0)
# rounded lip top
result = result.edges(selectors.BoxSelector((-1, -1, BASE_H+LIP_H-0.6),
                                            (W+1, LIP_T+1, BASE_H+LIP_H+0.6))).fillet(2.0)
# rounded panel top
result = result.edges(selectors.BoxSelector((-1, P3[0]-1, P3[1]-1.5),
                                            (W+1, P2[0]+1, P2[1]+1.5))).fillet(3.0)