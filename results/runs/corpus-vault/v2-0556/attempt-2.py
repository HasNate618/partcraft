import cadquery as cq
from math import radians, tan, cos

# ---------------- parameters (mm) ----------------
W      = 320.0    # overall width
D      = 140.0    # base depth (front to back)
T_BASE = 8.0      # base plate thickness
T_WALL = 5.0      # wall thickness (back panel, thumb tabs)
H_BACK = 240.0    # vertical height of the back above the base top
ANG    = 68.0     # back angle measured from the horizontal base
TAB_W  = 20.0     # thumb tab width
TAB_H  = 25.0     # thumb tab height above the base
FIL    = 4.0      # fillet where the back panel meets the base

a   = radians(90.0 - ANG)          # 22 deg lean from vertical
run = H_BACK * tan(a)              # horizontal run of the back  (96.97)
t_h = T_WALL / cos(a)              # horizontal cut thickness of the tilted wall (5.39)

y_back  = D - run                  # back face meets base top    (43.03)
y_front = y_back - t_h             # front face meets base top   (37.64)
zt      = T_BASE + H_BACK          # top of the back             (248)

# side profile in the YZ plane (y = depth, z = height), CCW
pts = [
    (0.0, 0.0),
    (D, 0.0),
    (D, T_BASE),
    (y_back, T_BASE),
    (D, zt),            # top back corner  -> plumb over rear edge
    (D - t_h, zt),      # top front corner
    (y_front, T_BASE),
    (0.0, T_BASE),
]

body = (cq.Workplane("YZ").polyline(pts).close()
        .extrude(W).translate((-W / 2.0, 0.0, 0.0)))
# round the two inside corners where the angled back springs off the base
spring = body.edges("|X").filter(
    lambda e: abs(e.center().Z - T_BASE) < 1e-6 and 20.0 < e.center().Y < 60.0)
body = body.fillet(FIL, spring)

# ---------------- two 20 mm thumb tabs at the bottom front ----------------
tab = (cq.Workplane("XY")
       .box(TAB_W, T_WALL, TAB_H + 1.0, centered=(True, False, False))
       .translate((W / 2.0 - TAB_W / 2.0, 0.0, T_BASE - 1.0)))
tab = tab.edges(">Z").fillet(1.5)          # soften the tab tops
tab2 = tab.mirror("YZ")
body = body.union(tab).union(tab2)

# round the two top corners of the back panel
top_edges = body.edges("|Y").filter(
    lambda e: e.center().Z > zt - 1.0 and abs(e.center().X) > W / 2.0 - 1.0)
body = body.fillet(12.0, top_edges)

result = body.clean()