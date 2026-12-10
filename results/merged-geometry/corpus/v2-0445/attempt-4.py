import cadquery as cq

W, D, H, T, FR = 500.0, 220.0, 90.0, 6.0, 3.0
HOLE_D, HOLE_SET = 40.0, 40.0

base = (cq.Workplane("XY")
        .box(W, D, T, centered=(True, True, False))
        .translate((0, 0, H - T)))
for sx in (-1, 1):
    base = base.union(cq.Workplane("XY").box(T, D, H, centered=(True, True, False))
                      .translate((sx * (W - T) / 2.0, 0, 0)))
base = base.cut(cq.Workplane("XY").workplane(offset=H - T - 5.0)
                .center(0, D / 2.0 - HOLE_SET).circle(HOLE_D / 2.0).extrude(20.0))
solid = base.val()
print("raw volume", solid.Volume())

G = {"V": [], "TOP": [], "CEIL": [], "BO": [], "BI": [], "BY": []}
for e in solid.Edges():
    if e.geomType() != "LINE":
        continue
    bb = e.BoundingBox()
    zc = 0.5 * (bb.zmin + bb.zmax)
    vertical = bb.zmin < 1e-6 and bb.zmax > H - 1e-6
    if vertical and abs(abs(bb.xmin) - W / 2.0) < 1e-6:
        G["V"].append(e)
    elif abs(zc - H) < 1e-6:
        G["TOP"].append(e)
    elif abs(zc - (H - T)) < 1e-6:
        G["CEIL"].append(e)
    elif abs(zc) < 1e-6:
        xmin, xmax = bb.xmin, bb.xmax
        if abs(xmin - xmax) < 1e-6 and abs(abs(xmin) - W / 2.0) < 1e-6:
            G["BO"].append(e)
        elif abs(xmin - xmax) < 1e-6 and abs(abs(xmin) - (W / 2.0 - T)) < 1e-6:
            G["BI"].append(e)
        else:
            G["BY"].append(e)

log = ["counts: " + str({k: len(v) for k, v in G.items()})]

def attempt(name, keys):
    edges = [e for k in keys for e in G[k]]
    try:
        s = solid.fillet(FR, edges)
        log.append("OK   %-34s n=%2d vol=%.1f" % (name, len(edges), s.Volume()))
        return s
    except Exception as ex:
        log.append("FAIL %-34s n=%2d %s" % (name, len(edges), type(ex).__name__))
        return None

last_ok = None
for keys in [["V"], ["TOP"], ["CEIL"], ["BO"], ["V", "TOP"], ["V", "TOP", "BO"],
             ["V", "TOP", "BO", "BY"], ["V", "TOP", "BO", "BI", "BY"],
             ["V", "TOP", "CEIL"], ["V", "TOP", "CEIL", "BO"],
             ["V", "TOP", "CEIL", "BO", "BY"], ["V", "TOP", "CEIL", "BO", "BI"],
             ["V", "TOP", "CEIL", "BO", "BI", "BY"],
             ["V", "BO"], ["TOP", "BO"], ["V", "TOP", "BY"],
             ["V", "TOP", "BI"], ["V", "TOP", "CEIL", "BY"]]:
    s = attempt("+".join(keys), keys)
    if s is not None:
        last_ok = s

raise Exception("PROBE\n" + "\n".join(log))