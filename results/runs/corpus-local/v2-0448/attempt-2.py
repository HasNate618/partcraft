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

# ---- outer body: one extrusion, wedge + front lip (lip top half-rounded) ----
prof = (
    cq.Workplane("YZ")
    .moveTo(0, 0)
    .lineTo(0, LIP_H - LIP_T / 2.0)
    .threePointArc((LIP_T / 2.0, LIP_H), (LIP_T, LIP_H - LIP_T / 2.0))
    .lineTo(LIP_T, z_joint)
    .lineTo(D, HB)
    .lineTo(D, 0)
    .close()
)

outer = prof.extrude(W).translate((-W / 2.0, 0, 0)).edges().fillet(FIL)

# ---- inner cavity cutter: 5 mm walls, open underside ----
n_len = math.hypot(slope, 1.0)
iy = T / n_len
iz = -slope * T / n_len
a = slope
b = HF - a * iy + iz
zc_f = a * T + b
zc_b = a * (D - T) + b

cav_prof = (
    cq.Workplane("YZ")
    .polyline([(T, -1.0), (D - T, -1.0), (D - T, zc_b), (T, zc_f)]).close()
)
cavity = (
    cav_prof.extrude(W - 2 * T)
    .translate((-(W - 2 * T) / 2.0, 0, 0))
    .edges().fillet(FIL)
)

body = outer.cut(cavity)

# ---- five 30 x 8 ventilation slots through the sloped top ----
y_slot = 140.0
z_slot = HF + y_slot * slope
plane = cq.Plane(origin=(0, y_slot, z_slot), xDir=(1, 0, 0),
                 normal=(0, -slope, 1.0))

slots = (
    cq.Workplane(plane)
    .workplane(offset=1.0)
    .pushPoints([(-100, 0), (-50, 0), (0, 0), (50, 0), (100, 0)])
    .rect(30, 8)
    .extrude(-12)
)

body = body.cut(slots)

sel = cq.selectors.BoxSelector((-120, 120, 45), (120, 160, 85))
body = body.edges(sel).fillet(2.0)

result = body