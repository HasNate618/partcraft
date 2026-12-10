import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
R_OUT, R_IN, RIM_H = 55.0, 42.0, 16.0      # rim: 110 mm OD, 13 mm radial section, 16 mm tall
HUB_R, HUB_H = 14.0, 22.0                  # hub boss
BORE_R, FLAT_Y = 4.0, 3.0                  # 8 mm D-bore, flat 1 mm deep
N_FLUTES, FLUTE_R, FLUTE_DEPTH = 20, 6.0, 3.5
FLUTE_CR = R_OUT - FLUTE_DEPTH + FLUTE_R   # flute cylinder centre radius
N_SPOKES, SPOKE_W = 3, 9.0
S_Z0, S_Z1, S_R0, S_R1 = 0.0, 13.5, 6.0, 46.0
SCREW_R, SCREW_Z = 1.65, 11.0              # M4 tap-drill set-screw hole


def edge_rad(e):
    """radial position of an edge (works for lines and circles)"""
    if e.geomType() == "LINE":
        p = e.Center()
        return math.hypot(p.x, p.y)
    bb = e.BoundingBox()
    return max(abs(bb.xmin), abs(bb.xmax), abs(bb.ymin), abs(bb.ymax))


# ---------------- rim (comfortable top round-over, chamfered bed side) ----------------
rim = cq.Workplane("XY").circle(R_OUT).circle(R_IN).extrude(RIM_H)


def rim_circles(wp, radius, zval, tol=0.2):
    out = []
    for e in wp.edges("%CIRCLE").vals():
        bb = e.BoundingBox()
        if abs(edge_rad(e) - radius) < 0.5 and abs((bb.zmin + bb.zmax) / 2.0 - zval) < tol:
            out.append(e)
    return out


rim = rim.newObject(rim_circles(rim, R_OUT, 0.0)).chamfer(2.5)     # sits on the bed
rim = rim.newObject(rim_circles(rim, R_OUT, RIM_H)).fillet(5.0)    # palm side
rim = rim.newObject(rim_circles(rim, R_IN, 0.0)).chamfer(1.0)
rim = rim.newObject(rim_circles(rim, R_IN, RIM_H)).fillet(2.0)

# ---------------- hub ----------------
hub = cq.Workplane("XY").circle(HUB_R).extrude(HUB_H)
hub = hub.faces(">Z").edges().fillet(1.5)

# ---------------- three spokes ----------------
spokes = None
for i in range(N_SPOKES):
    a = 30.0 + 360.0 * i / N_SPOKES
    s = (cq.Workplane("XY")
         .box(S_R1 - S_R0, SPOKE_W, S_Z1 - S_Z0)
         .translate(((S_R0 + S_R1) / 2.0, 0, (S_Z0 + S_Z1) / 2.0))
         .rotate((0, 0, 0), (0, 0, 1), a))
    spokes = s if spokes is None else spokes.union(s)

part = rim.union(hub).union(spokes)

# ---------------- soften the spoke junctions ----------------
try:
    cand = [e for e in part.edges("|Z").vals()
            if abs(edge_rad(e) - R_IN) < 0.6 or abs(edge_rad(e) - HUB_R) < 0.6]
    if cand:
        part = part.newObject(cand).fillet(3.0)
except Exception:
    pass

# ---------------- grip flutes around the rim ----------------
tool = None
for i in range(N_FLUTES):
    a = math.radians(360.0 * i / N_FLUTES)
    f = (cq.Workplane("XY").circle(FLUTE_R).extrude(RIM_H + 4.0)
         .translate((FLUTE_CR * math.cos(a), FLUTE_CR * math.sin(a), -2.0)))
    tool = f if tool is None else tool.union(f)
part = part.cut(tool)

# ---------------- D-bore ----------------
dtool = cq.Workplane("XY").circle(BORE_R).extrude(HUB_H + 10.0).translate((0, 0, -5.0))
seg = (cq.Workplane("XY").box(2 * BORE_R + 2.0, 2 * BORE_R, HUB_H + 20.0)
       .translate((0, FLAT_Y + BORE_R, HUB_H / 2.0)))
dtool = dtool.cut(seg)
part = part.cut(dtool)

# ---------------- radial set-screw hole (onto the flat) ----------------
screw = (cq.Workplane("XY").circle(SCREW_R).extrude(HUB_R + 4.0)
         .rotate((0, 0, 0), (1, 0, 0), -90)
         .translate((0, FLAT_Y, SCREW_Z)))
part = part.cut(screw)

result = part