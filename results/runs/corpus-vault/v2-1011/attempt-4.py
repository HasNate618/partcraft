import cadquery as cq

# ---------------- parameters (mm) ----------------
BODY_D, BODY_H = 12.0, 8.0     # boss diameter / height
HOLE_D = 5.0                   # M6 tap-drill bore (tap M6 x 1.0)
WING_TH = 5.0                  # wing thickness (across Y)
REACH, TIP_TOP, TIP_BOT = 14.5, 13.5, 10.0
FIL_R = 1.4                    # wing edge rounding

# ---------------- boss ----------------
boss = cq.Workplane("XY").circle(BODY_D / 2).extrude(BODY_H)

# ---------------- wing silhouette drawn in the XZ plane ----------------
under = [(0.0, 1.8), (4.5, 2.6), (8.5, 4.6), (11.5, 7.2), (13.8, 9.6), (REACH, TIP_BOT)]
over = [(REACH, TIP_TOP), (11.5, 12.6), (7.0, 10.4), (3.0, 8.8), (0.0, 8.0)]

profile = (cq.Workplane("XZ")
           .moveTo(*under[0])
           .spline(under[1:])
           .lineTo(*over[0])
           .spline(over[1:])
           .close())

wing_solid = profile.extrude(WING_TH / 2, both=True).val()

# round the wing edges (shape level, argument order agnostic)
w_edges = [e for e in wing_solid.Edges() if e.Center().x > 0.5]
for args in ((FIL_R, w_edges), (w_edges, FIL_R)):
    try:
        wing_solid = wing_solid.fillet(*args)
        break
    except Exception:
        pass

wing = cq.Workplane("XY").newObject([wing_solid])
nut = boss.union(wing).union(wing.mirror("YZ"))

# ---------------- bore ----------------
nut = nut.cut(cq.Workplane("XY").circle(HOLE_D / 2).extrude(30).translate((0, 0, -3)))


# ---------------- chamfers (shape level) ----------------
def chamfer_edges(wp, size, pred):
    solid = wp.val()
    sel = [e for e in solid.Edges() if pred(e)]
    if not sel:
        return wp
    for args in ((size, sel), (sel, size), (size, size, sel)):
        try:
            return cq.Workplane("XY").newObject([solid.chamfer(*args)])
        except Exception:
            continue
    return wp


low = lambda e: abs(e.Center().z) < 0.3
nut = chamfer_edges(nut, 0.5, lambda e: low(e) and (e.Center().x ** 2 + e.Center().y ** 2) < 8.0)
nut = chamfer_edges(nut, 1.0, lambda e: low(e) and (e.Center().x ** 2 + e.Center().y ** 2) > 8.0)

result = nut