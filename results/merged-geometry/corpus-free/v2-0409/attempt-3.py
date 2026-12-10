import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
PANEL_W   = 210.0   # tablet rest width
PANEL_L   = 200.0   # slope length of the back panel
PANEL_T   = 5.0     # panel thickness
ANGLE     = 60.0    # panel angle from horizontal
PAN_Y0    = 22.0    # world Y of the panel front-face origin
BASE_W    = 220.0
BASE_D    = 160.0
BASE_T    = 5.0
LIP_TOP   = 20.0    # height of the front tray lip
LIP_FRONT = 18.0    # Y of the lip front face
RIB_X     = 95.0    # rib centreline
RIB_T     = 8.0     # rib thickness

c = math.cos(math.radians(ANGLE))
s = math.sin(math.radians(ANGLE))
PZ0 = PANEL_T * c                      # panel z-origin offset

y_back  = lambda z: PAN_Y0 + PANEL_T*s + z*(c/s)
y_front = lambda z: PAN_Y0 + (z - PZ0)*(c/s)

# ---------------- base plate ----------------
base = (cq.Workplane("XY")
        .box(BASE_W, BASE_D, BASE_T, centered=(True, True, False))
        .translate((0, BASE_D/2, 0))
        .edges("|Z").fillet(12))

# ---------------- back panel (built flat, then tilted) ----------------
panel = (cq.Workplane("XY")
         .center(0, PANEL_L/2)
         .rect(PANEL_W, PANEL_L)
         .extrude(-PANEL_T))

# cooling / weight-saving window
win = (cq.Workplane("XY").center(0, 120).rect(140, 84)
       .extrude(8, both=True).edges("|Z").fillet(14))
# charging-cable slot near the bottom edge
slot = (cq.Workplane("XY").center(0, 42).rect(40, 14)
        .extrude(8, both=True).edges("|Z").fillet(6.9))

panel = panel.cut(win).cut(slot).edges(">Y").fillet(2.0)
panel = panel.rotate((0, 0, 0), (1, 0, 0), ANGLE).translate((0, PAN_Y0, PZ0))

# ---------------- front tray lip ----------------
back_y = y_front(LIP_TOP)
lip = (cq.Workplane("XY")
       .box(PANEL_W, back_y - LIP_FRONT, LIP_TOP, centered=(True, True, False))
       .translate((0, (back_y + LIP_FRONT)/2.0, 0)).edges(">Z").fillet(3.0))

# ---------------- side support ribs ----------------
zA, zD = 150.0, 128.0
pts = [(y_back(zA) - 1.0, zA),
       (153.0, 0.0),
       (139.0, 0.0),
       (y_back(zD) - 1.0, zD)]
rib = cq.Workplane("YZ").polyline(pts).close().extrude(RIB_T/2, both=True)
ribs = rib.translate((RIB_X, 0, 0)).union(rib.translate((-RIB_X, 0, 0)))

result = base.union(panel).union(lip).union(ribs)