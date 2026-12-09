import cadquery as cq
import math

W = 320.0
D = 240.0
HF = 12.0
HB = 110.0
T = 5.0
LIP_H = 60.0
LIP_T = 8.0
FIL = 4.0

slope = (HB - HF) / D
z_joint = HF + LIP_T * slope

# ---- outer body: single extrusion of wedge + front lip profile ----
prof = [(0, 0), (0, LIP_H), (LIP_T, LIP_H), (LIP_T, z_joint), (D, HB), (D, 0)]

outer = (
    cq.Workplane("YZ")
    .polyline(prof).close()
    .extrude(W)
    .translate((-W / 2.0, 0, 0))
    .edges().fillet(FIL)
)

# ---- inner cavity cutter (5 mm walls, open underside) ----
# inward normal of top slope, offset 5 mm
n_len = math.hypot(slope, 1.0)
ny = 1.0 / n_len          # +y component of inward normal * 1
nz = -slope / n_len
iy = ny * T
iz = nz * T
# inner top line: z = a*y + b
a = slope
b = HF - a * iy + iz

zc_f = a * T + b           # at y = T
zc_b = a * (D - T) + b     # at y = D - T

cav_prof = [(T, -1.0), (D - T, -1.0), (D - T, zc_b), (T, zc_f)]

cavity = (
    cq.Workplane("YZ")
    .polyline(cav_prof).close()
    .extrude(W - 2 * T)
    .translate((-(W - 2 * T) / 2.0, 0, 0))
    .edges().fillet(FIL)
)

body = outer.cut(cavity)

# ---- ventilation slots: five 30 x 8 through the sloped top ----
y_slot = 140.0
z_slot = HF + y_slot * slope
plane = cq.Plane(origin=(0, y_slot, z_slot), xDir=(1, 0, 0),
                 normal=(0, -slope, 1.0))
slot_ctrs = [(-100, 0), (-50, 0), (0, 0), (50, 0), (100, 0)]

slots = (
    cq.Workplane(plane)
    .workplane(offset=1.0)
    .pushPoints(slot_ctrs)
    .rect(30, 8)
    .extrude(-12)
)

body = body.cut(slots)

# light fillet on the slot rims only
slot_edges = body.edges(cq.selectors.BoxSelector(
    (-120, 120, 45), (120, 160, 85)))
body = body.edges(cq.selectors.BoxSelector(
    (-120, 120, 45), (120, 160, 85))).fillet(2.0)

result = body