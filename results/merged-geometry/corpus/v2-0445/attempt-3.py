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

V, TOP, CEIL, BOT_OUT, BOT_IN, BOT_Y = [], [], [], [], [], []
for e in solid.Edges():
    if e.geomType() != "LINE":
        continue
    bb = e.BoundingBox()
    zc = 0.5 * (bb.zmin + bb.zmax)
    vertical = bb.zmin < 1e-6 and bb.zmax > H - 1e-6
    if vertical and abs(abs(bb.xmin) - W / 2.0) < 1e-6:
        V.append(e)
    elif abs(zc - H) < 1e-6:
        TOP.append(e)
    elif abs(zc - (H - T)) < 1e-6:
        CEIL.append(e)
    elif abs(zc) < 1e-6:
        if abs(abs(bb.xmin) - W / 2.0) < 1e-6 and abs(bb.xmax - W / 2.0) < 1e-6:
            BOT_OUT.append(e)
        elif abs(abs(bb.xmin) - (W / 2.0 - T)) < 1e-6 and abs(bb.xmax - (W / 2.0 - T)) < 1e-6:
            BOT_IN.append(e)
        else:
            BOT_Y.append(e)
print("counts V,TOP,CEIL,BOT_OUT,BOT_IN,BOT_Y =",
      len(V), len(TOP), len(CEIL), len(BOT_OUT), len(BOT_IN), len(BOT_Y))

def trial(name, groups):
    edges = [e for g in groups for e in g]
    try:
        s = solid.fillet(FR, edges)
        print("OK  ", name, "n=", len(edges), "vol=", round(s.Volume(), 1))
        return s
    except Exception as ex:
        print("FAIL", name, "n=", len(edges), type(ex).__name__)
        return None

best = None
for name, groups in [
    ("V", [V]),
    ("V+TOP", [V, TOP]),
    ("V+TOP+CEIL", [V, TOP, CEIL]),
    ("V+TOP+BOT_OUT", [V, TOP, BOT_OUT]),
    ("V+TOP+BOT_OUT+BOT_Y", [V, TOP, BOT_OUT, BOT_Y]),
    ("V+TOP+BOT_OUT+BOT_IN+BOT_Y", [V, TOP, BOT_OUT, BOT_IN, BOT_Y]),
    ("V+TOP+CEIL+BOT_OUT", [V, TOP, CEIL, BOT_OUT]),
    ("V+TOP+CEIL+BOT_OUT+BOT_Y", [V, TOP, CEIL, BOT_OUT, BOT_Y]),
    ("ALL20", [V, TOP, CEIL, BOT_OUT, BOT_IN, BOT_Y]),
]:
    s = trial(name, groups)
    if s is not None:
        best = s

result = best if best is not None else solid
print("final volume:", round(result.Volume(), 1))