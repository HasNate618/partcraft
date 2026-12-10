import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 260.0, 180.0, 60.0            # overall width / depth / height
TOP_T, SIDE_T, BACK_T = 6.0, 6.0, 5.0   # panel thicknesses
R = 3.0                                  # fillet radius

SLOT_L, SLOT_W, PITCH, N_SLOTS = 20.0, 5.0, 30.0, 9   # 20 mm slots @ 30 mm pitch
NOTCH_W, NOTCH_D = 40.0, 25.0                          # rear cable notch

EPS = 1.0  # small overlap for robust booleans

def box_at(cx, cy, z0, lx, ly, lz):
    """Axis aligned box, footprint centred at (cx, cy), sitting on z0."""
    return (cq.Workplane("XY")
            .box(lx, ly, lz, centered=(True, True, False))
            .translate((cx, cy, z0)))

# ---------------- one-piece frame ----------------
side_l = box_at(-(W - SIDE_T) / 2.0, 0.0, 0.0, SIDE_T, D, H)
side_r = box_at( (W - SIDE_T) / 2.0, 0.0, 0.0, SIDE_T, D, H)
top    = box_at(0.0, 0.0, H - TOP_T, W, D, TOP_T)
back   = box_at(0.0, (D - BACK_T) / 2.0, 0.0,
                W - 2.0 * SIDE_T + 2.0 * EPS, BACK_T, H - TOP_T + EPS)

frame = side_l.union(side_r).union(top).union(back)

# ---------------- 3 mm fillets: outer vertical corners + top rim ----------------
def outer_corner_edges(wp):
    sel = []
    for e in wp.edges().vals():
        bb = e.BoundingBox()
        if bb.xlen < 1e-4 and bb.ylen < 1e-4 and abs(abs(e.Center().x) - W / 2.0) < 1e-4:
            sel.append(e)
    return sel

def top_rim_edges(wp):
    sel = []
    for e in wp.edges().vals():
        bb = e.BoundingBox()
        if bb.zlen < 1e-4 and abs(bb.zmin - H) < 1e-4:
            c = e.Center()
            if abs(c.x) > W / 2.0 - 1e-3 or abs(c.y) > D / 2.0 - 1e-3:
                sel.append(e)
    return sel

frame = frame.newObject(outer_corner_edges(frame) + top_rim_edges(frame)).fillet(R)

# ---------------- ventilation slots ----------------
xs = [(i - (N_SLOTS - 1) / 2.0) * PITCH for i in range(N_SLOTS)]
cutters = [box_at(x, 0.0, H - TOP_T - EPS, SLOT_W, SLOT_L, TOP_T + 2 * EPS) for x in xs]

# cable notch: through the top plate at the rear centre + matching slot in the back panel
cutters.append(box_at(0.0, D / 2.0 - NOTCH_D / 2.0, H - TOP_T - EPS,
                      NOTCH_W, NOTCH_D + EPS, TOP_T + 2 * EPS))
cutters.append(box_at(0.0, (D - BACK_T) / 2.0, -EPS,
                      NOTCH_W, BACK_T + 2 * EPS, H - TOP_T + EPS))

cutter = cutters[0]
for c in cutters[1:]:
    cutter = cutter.union(c)

result = frame.cut(cutter).clean()