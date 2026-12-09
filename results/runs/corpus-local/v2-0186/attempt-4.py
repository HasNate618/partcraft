import cadquery as cq
import math

t30 = math.radians(30.0)
tn, cs, sn = math.tan(t30), math.cos(t30), math.sin(t30)

BASE_L, BASE_W, BASE_T = 90.0, 50.0, 6.0
H = 42.0                       # cushion height above base top (before edge rounding)
CUSH_W, CH_W, CH_D = 33.0, 25.0, 15.0   # 25 + 2*4mm walls
L_CUSH = 48.0
bx, fx = L_CUSH / 2.0, -L_CUSH / 2.0
z_back = BASE_T + H                   # 46
z_front = z_back - L_CUSH * tn        # 18.29

def f_try(wp, getter, radii):
    for r in radii:
        try:
            sel = getter(wp)
            if sel.val() is None:
                continue
            out = sel.fillet(r)
            if out.val() is not None:
                return out
        except Exception:
            continue
    return wp

# ---------------- base plate ----------------
base = cq.Workplane("XY").box(BASE_L, BASE_W, BASE_T, centered=(True, True, False))
base = f_try(base, lambda w: w.edges("|Z"), [5, 4, 3, 2, 1])
base = f_try(base, lambda w: w.faces(">Z").edges(), [5, 4, 3, 2, 1])
base = f_try(base, lambda w: w.faces("<Z").edges(), [0.8, 0.5])

# ---------------- inclined cushion ----------------
prof = [(fx, BASE_T), (bx, BASE_T), (bx, z_back), (fx, z_front)]
cush = cq.Workplane("XZ").polyline(prof).close().extrude(CUSH_W / 2.0, both=True)
cush = f_try(cush, lambda w: w.edges("|Z"), [5, 4, 3, 2])

# ---------------- strap channel (25 wide x 15 deep, 4 mm walls) ----------------
n = cq.Vector(sn, 0, cs)          # outward normal of the 30 deg top face
xd = cq.Vector(-cs, 0, -sn)       # down-slope direction
tb = cq.Vector(bx, 0, z_back)
SL = 48.0                         # trough length along the slope (leaves ~5 mm floor)
pl = cq.Plane(origin=tb + n * 20.0, xDir=xd, normal=n)
cut = cq.Workplane(pl).center(SL / 2.0, 0).rect(SL, CH_W).extrude(-35.0)
cush = cush.cut(cut)

box_up = cq.selectors.BoxSelector((-100, -100, BASE_T + 0.5), (100, 100, 100))
cush = f_try(cush, lambda w: w.edges(box_up), [5, 4, 3, 2.5, 2, 1.5, 1.0])

# ---------------- union + blend cushion into base ----------------
body = base.union(cush)
jb = cq.selectors.BoxSelector((fx - 0.5, -CUSH_W / 2 - 0.5, BASE_T - 0.3),
                              (bx + 0.5, CUSH_W / 2 + 0.5, BASE_T + 0.3))
body = f_try(body, lambda w: w.edges(jb), [4, 3.5, 3, 2.5, 2, 1.5, 1.0])

result = body.clean()