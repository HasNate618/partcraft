import cadquery as cq
import math

W, D, H = 220.0, 150.0, 200.0          # overall width / depth / height
T_SIDE, T_BACK = 8.0, 5.0              # panel thicknesses
SHELF_D, LIP_H, LIP_T, T_SHELF = 45.0, 20.0, 8.0, 8.0
R_TOP, R_FIL = 30.0, 4.0               # corner radius / fillet radius
A = math.radians(12.0)                 # back panel angle from vertical
ta, sa, ca = math.tan(A), math.sin(A), math.cos(A)

Y0 = 3.0                               # shelf rear face (tucked into back panel)
Y1 = Y0 + SHELF_D                      # 48  shelf / lip front face
YL = Y1 - LIP_T                        # 40  lip rear face
ZT = T_SHELF + LIP_H                   # 28  lip top

def bf(z):                             # Y of back-panel front face at height z
    return (T_BACK + z * sa) / ca

# ---------- outer side profile, extruded over the full width ----------
b_cy = H * ta + R_TOP / ca             # centre of the rear top round
prof = (cq.Workplane("YZ")
        .moveTo(0, 0)
        .lineTo(D, 0)
        .lineTo(D, H - R_TOP)
        .threePointArc((D - R_TOP + R_TOP * 0.70711, H - R_TOP + R_TOP * 0.70711),
                       (D - R_TOP, H))
        .lineTo(b_cy, H)
        .threePointArc((b_cy + R_TOP * math.cos(math.radians(129.0)),
                        H - R_TOP + R_TOP * math.sin(math.radians(129.0))),
                       (b_cy + R_TOP * math.cos(math.radians(168.0)),
                        H - R_TOP + R_TOP * math.sin(math.radians(168.0))))
        .close())
prism = prof.extrude(W)

left  = prism.intersect(cq.Workplane("XY").box(T_SIDE, 600, 600, centered=(False, True, True)))
right = prism.intersect(cq.Workplane("XY").box(T_SIDE, 600, 600, centered=(False, True, True))
                        .translate((W - T_SIDE, 0, 0)))
slab  = (cq.Workplane("XY").box(W, T_BACK, 600, centered=(False, False, True))
         .rotate((0, 0, 0), (1, 0, 0), -12.0))
back  = prism.intersect(slab)
shelf = (cq.Workplane("XY").box(W - 2 * T_SIDE, SHELF_D, T_SHELF, centered=(False, False, False))
         .translate((T_SIDE, Y0, 0)))
lip   = (cq.Workplane("XY").box(W - 2 * T_SIDE, LIP_T, ZT, centered=(False, False, False))
         .translate((T_SIDE, YL, 0)))

body = back.union(left).union(right).union(shelf).union(lip)
sol = body.solids().val()

# ---------- 4 mm fillets on every internal panel joint ----------
targets = [
    ((T_SIDE, 0, T_SHELF),      (0, 1, 0),   6.0,  40.5),   # shelf top <-> side panel
    ((W - T_SIDE, 0, T_SHELF),  (0, 1, 0),   6.0,  40.5),
    ((0, YL, T_SHELF),          (1, 0, 0),   7.0, 213.0),   # lip rear <-> shelf top
    ((0, bf(T_SHELF), T_SHELF), (1, 0, 0),   7.0, 213.0),   # back panel <-> shelf top
    ((T_SIDE, bf(0), 0),        (0, sa, ca), 7.0, 165.0),   # back panel <-> side panel
    ((W - T_SIDE, bf(0), 0),    (0, sa, ca), 7.0, 165.0),
    ((T_SIDE, YL, 0),           (0, 0, 1),   7.5,  28.5),   # lip rear <-> side panel
    ((W - T_SIDE, YL, 0),       (0, 0, 1),   7.5,  28.5),
    ((T_SIDE, Y1, 0),           (0, 0, 1),  -0.5,  28.5),   # front face <-> side panel
    ((W - T_SIDE, Y1, 0),       (0, 0, 1),  -0.5,  28.5),
]

def on_line(e, p0, d, t0, t1, tol=0.6):
    if e.geomType() != "LINE":
        return False
    a, b = e.startPoint(), e.endPoint()
    ev = b.sub(a)
    if ev.Length < 0.5:
        return False
    dv = cq.Vector(*d).normalized()
    if abs(ev.normalized().dot(dv)) < 0.995:
        return False
    c = e.Center().sub(cq.Vector(*p0))
    t = c.dot(dv)
    if t < t0 or t > t1:
        return False
    return c.sub(dv.multiply(t)).Length < tol

picked = []
for e in sol.Edges():
    for tgt in targets:
        if on_line(e, *tgt):
            picked.append(e)
            break

print("internal edges found:", len(picked), "of", len(sol.Edges()))
res = sol.fillet(R_FIL, picked) if picked else sol
result = cq.Workplane("XY").newObject([res])
print(result.val().isValid())