import cadquery as cq

# --- parameters (mm) ---
L, W, H = 400.0, 60.0, 40.0     # assembled trough envelope
T = 3.0                          # wall / base / flange thickness
SLOT = 12.0                      # cable slot in the top
TAB_L, TAB_W, TAB_Y = 20.0, 14.0, 18.0
SCREW_D = 4.0
LAP = 20.0                       # length of the interlocking half-lap splice
CLEAR = 0.15                     # per-surface clearance for the splice

# ---------- one continuous 400 mm trough ----------
def shell():
    body = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
    cav = (cq.Workplane("XY")
           .box(L + 2.0, W - 2.0 * T, H - T, centered=(True, True, False))
           .translate((0, 0, T)))
    body = body.cut(cav)
    fw = (W - SLOT) / 2.0
    fy = SLOT / 2.0 + fw / 2.0
    for s in (1, -1):
        body = body.union(cq.Workplane("XY")
                          .box(L, fw, T, centered=(True, True, False))
                          .translate((0, s * fy, H - T)))
    return body

def add_tabs(body):
    for sx in (1, -1):
        for sy in (1, -1):
            body = body.union(cq.Workplane("XY")
                              .box(TAB_L, TAB_W, T, centered=(True, True, False))
                              .translate((sx * (L / 2 + TAB_L / 2), sy * TAB_Y, 0)))
    pts = [(sx * (L / 2 + TAB_L / 2), sy * TAB_Y) for sx in (1, -1) for sy in (1, -1)]
    holes = (cq.Workplane("XY").pushPoints(pts)
             .circle(SCREW_D / 2).extrude(T + 2.0).translate((0, 0, -1.0)))
    return body.cut(holes)

full = add_tabs(shell())

# ---------- split into two printable halves with a half-lap splice ----------
def slab(xmin, xmax):
    return (cq.Workplane("XY")
            .box(xmax - xmin, W + 40.0, H + 40.0, centered=(True, True, False))
            .translate(((xmin + xmax) / 2.0, 0, -20.0)))

def inset_slab(off):
    return (cq.Workplane("XY")
            .box(L + 6.0, W - 2.0 * off, H - 2.0 * off, centered=(True, True, False))
            .translate((0, 0, off)))

outer_lap = full.cut(inset_slab(1.5 - CLEAR))          # outer skin of the joint
inner_lap = full.intersect(inset_slab(1.5 + CLEAR))    # inner core of the joint

halfA = full.intersect(slab(-1e3, 0.0)).union(outer_lap.intersect(slab(0.0, LAP)))
halfB = full.intersect(slab(LAP, 1e3)).union(inner_lap.intersect(slab(0.0, LAP)))

result = halfA.union(halfB)