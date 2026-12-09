import cadquery as cq
import math

# ---------- parameters (mm) ----------
W       = 200.0          # stand width (X)
D       = 215.0          # footprint depth (Y)
DECK_Z0 = 10.0           # deck height at the front edge
H       = 96.0           # total height at the back
SLOPE   = (H - DECK_Z0) / D          # 0.40 -> ~21.8 deg deck angle
LIP_H   = 15.0           # front lip height above deck
LIP_T   = 10.0           # front lip thickness

def dz(y):
    return DECK_Z0 + SLOPE * y

# ---------- main wedge body ----------
# profile drawn in the YZ plane, extruded along +X
pts = [
    (0.0, 0.0),
    (D, 0.0),
    (D, H),
    (LIP_T, dz(LIP_T)),               # deck surface at lip base
    (LIP_T, dz(LIP_T) + LIP_H),       # lip inner top
    (0.0, DECK_Z0 + LIP_H),           # lip outer top
]
body = cq.Workplane("YZ").polyline(pts).close().extrude(W)

# ---------- soften the back corners with flat chamfers (print-friendly) ----------
body = body.edges(cq.selectors.BoxSelector((-1, 206, 91), (201, 221, 100))).chamfer(6.0)
body = body.edges(cq.selectors.BoxSelector((-1, 206, 1), (201, 221, 85))).chamfer(10.0)

# ---------- ventilation / weight-relief slots (through, vertical walls) ----------
n_slot = 6
wall   = 14.0
sw     = 14.0
inner  = W - 2 * wall
pitch  = inner / n_slot
y0, y1 = 45.0, 180.0

centers = [(wall + pitch * (i + 0.5), 0.5 * (y0 + y1)) for i in range(n_slot)]
slots = (cq.Workplane("XY")
         .workplane(offset=-5.0)
         .pushPoints(centers)
         .rect(sw, y1 - y0)
         .extrude(H + 20.0))

result = body.cut(slots)