import cadquery as cq
from math import atan, cos

# ---------------- parameters (mm) ----------------
W, D   = 320.0, 240.0     # width (X), depth (Y)
HF, HB = 12.0, 110.0      # top height at front / back edge
T      = 5.0              # wall thickness
LIP_H  = 60.0             # front lip height
LIP_T  = 8.0              # front lip thickness (Y)
R      = 4.0              # main fillet radius
RS     = 1.5              # slot mouth fillet
N_SLOT, SLOT_L, SLOT_W, SLOT_Y = 5, 30.0, 8.0, 115.0

slope = (HB - HF) / D                       # rise per mm of depth
t_off = T / cos(atan(slope))                # vertical offset of cavity ceiling

def ztop(y):
    return HF + slope * y

# ---------------- outer solid: wedge + front lip as one prism ----------------
outer = (cq.Workplane("YZ")
         .polyline([(0.0, 0.0), (D, 0.0), (D, HB),
                    (LIP_T, ztop(LIP_T)), (LIP_T, LIP_H), (0.0, LIP_H)])
         .close()
         .extrude(W))

# ---------------- 4 mm fillets on the outer edges ----------------
def try_fillet(wp, r, sel=None):
    try:
        cand = wp.edges(sel).fillet(r) if sel is not None else wp.edges().fillet(r)
        s = cand.val()
        if s.isValid() and s.Volume() > 100.0:
            return cand
    except Exception:
        pass
    return None

body = try_fillet(outer, R)                                  # every outer edge
if body is None:                                             # fallback: profile loops only
    body = try_fillet(outer, R, lambda e: abs(e.center().x) < 0.01 or abs(e.center().x - W) < 0.01)
if body is None:
    body = outer

# ---------------- hollow it out, open underside ----------------
cav = (cq.Workplane("YZ")
       .polyline([(T, -20.0), (D - T, -20.0),
                  (D - T, ztop(D - T) - t_off), (T, ztop(T) - t_off)])
       .close()
       .extrude(W - 2 * T)
       .translate((T, 0, 0)))
body = body.cut(cav)

# ---------------- five 30 x 8 ventilation slots ----------------
pitch = W / N_SLOT
for i in range(N_SLOT):
    cx = pitch * (i + 0.5)
    cut = (cq.Workplane("XY")
           .box(SLOT_L, SLOT_W, 300.0, centered=False)
           .translate((cx - SLOT_L / 2.0, SLOT_Y - SLOT_W / 2.0, -20.0)))
    body = body.cut(cut)

# ---------------- soften the slot mouths ----------------
def is_slot_edge(e):
    c = e.center()
    return 105.0 < c.y < 125.0 and 10.0 < c.x < 310.0 and c.z > 40.0

b2 = try_fillet(body, RS, is_slot_edge)
if b2 is not None:
    body = b2

result = body