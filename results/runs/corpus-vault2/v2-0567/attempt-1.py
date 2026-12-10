import cadquery as cq
import math

# ---------------- parameters ----------------
W, D, H = 200.0, 100.0, 120.0   # width (X), depth (Y), back height (Z)
BASE_T   = 8.0                  # base plate thickness
ANG      = 70.0                 # slot / backrest angle from horizontal
PANEL_T  = 15.0                 # backrest plate thickness (perpendicular)
RIB_T    = 4.0                  # slot side-wall thickness
RIB_PROJ = 20.0                 # how far slot walls stand off the backrest
Y_F0     = 30.0                 # where backrest face meets base top

a  = math.radians(ANG)
sa, ca = math.sin(a), math.cos(a)

y_f1 = Y_F0 + (H - BASE_T) / math.tan(a)   # top of backrest face
y_b0 = Y_F0 + PANEL_T / sa                 # back face @ base
y_b1 = y_f1 + PANEL_T / sa                 # back face @ top
off  = RIB_PROJ / sa                       # horizontal offset of wall front edge

# ---------------- base plate ----------------
base = cq.Workplane("XY").box(W, D, BASE_T, centered=(False, False, False))

# ---------------- inclined backrest ----------------
panel = (cq.Workplane("YZ")
         .polyline([(Y_F0, BASE_T), (y_f1, H), (y_b1, H), (y_b0, BASE_T)])
         .close()
         .extrude(W))

body = base.union(panel)

# ---------------- slot side walls (4 mm) ----------------
# slot 1 = 12 mm wide, slot 2 = 9 mm wide, centres 40 mm apart (x=80 / x=120)
rib_pts = [(Y_F0, BASE_T), (y_f1, H), (y_f1 - off, H), (Y_F0 - off, BASE_T)]
walls = [(70.0, 74.0), (86.0, 90.0), (111.5, 115.5), (124.5, 128.5)]
for x0, x1 in walls:
    body = body.union(
        cq.Workplane("YZ", origin=(x0, 0, 0))
        .polyline(rib_pts).close().extrude(x1 - x0))

# ---------------- 8 mm cable channel through the base ----------------
chan = (cq.Workplane("XY", origin=(76.0, -1.0, -1.0))
        .box(8.0, 31.0, BASE_T + 2.0, centered=(False, False, False)))
body = body.cut(chan)

# ---------------- small print-friendly details ----------------
body = body.edges("|X and >Z").chamfer(1.2) if False else body

result = body