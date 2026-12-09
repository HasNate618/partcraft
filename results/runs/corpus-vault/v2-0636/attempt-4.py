import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 400.0, 60.0, 40.0      # assembled trough envelope
T = 3.0                           # wall / base / flange thickness
SLOT = 12.0                       # cable slot along the top
TAB_L, TAB_W, TAB_Y = 20.0, 14.0, 18.0
SCREW_D = 4.0
LAP = 20.0                        # splice overlap length
CLEAR = 0.15                      # glue clearance per mating surface
BRK_W, BRK_T = 5.0, 0.8           # breakaway tab width / thickness
GAP = 6.0                         # gap between the two halves on the plate

# ---------------- the 400 mm trough ----------------
def trough():
    body = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
    cav = (cq.Workplane("XY")
           .box(L + 2.0, W - 2.0 * T, H - T, centered=(True, True, False))
           .translate((0, 0, T)))
    body = body.cut(cav)
    fw = (W - SLOT) / 2.0                     # top flange width
    fy = SLOT / 2.0 + fw / 2.0
    for s in (1, -1):
        body = body.union(cq.Workplane("XY")
                          .box(L, fw, T, centered=(True, True, False))
                          .translate((0, s * fy, H - T)))
    for sx in (1, -1):
        for sy in (1, -1):
            body = body.union(cq.Workplane("XY")
                              .box(TAB_L, TAB_W, T, centered=(True, True, False))
                              .translate((sx * (L / 2 + TAB_L / 2), sy * TAB_Y, 0)))
    pts = [(sx * (L / 2 + TAB_L / 2), sy * TAB_Y) for sx in (1, -1) for sy in (1, -1)]
    holes = (cq.Workplane("XY").pushPoints(pts)
             .circle(SCREW_D / 2).extrude(T + 2.0).translate((0, 0, -1.0)))
    return body.cut(holes)

full = trough()

# ---------------- split into two halves with a half-lap splice ----------------
def slab(xmin, xmax):
    return (cq.Workplane("XY")
            .box(xmax - xmin, W + 40.0, H + 40.0, centered=(True, True, False))
            .translate(((xmin + xmax) / 2.0, 0, -20.0)))

def inset_slab(off):
    return (cq.Workplane("XY")
            .box(L + 6.0, W - 2.0 * off, H - 2.0 * off, centered=(True, True, False))
            .translate((0, 0, off)))

outer_lap = full.cut(inset_slab(1.5 - CLEAR))         # outer skin of the splice
inner_lap = full.intersect(inset_slab(1.5 + CLEAR))   # inner core of the splice

halfA = full.intersect(slab(-1e3, 0.0)).union(outer_lap.intersect(slab(0.0, LAP)))
halfB = full.intersect(slab(LAP, 1e3)).union(inner_lap.intersect(slab(0.0, LAP)))

# ---------------- print-plate layout: side by side, joined by breakaway tabs ----
dy = W / 2.0 + GAP / 2.0
halfA = halfA.translate((100.0, -dy, 0.0))    # x -120..120, y -63..-3
halfB = halfB.translate((-110.0, dy, 0.0))    # x -110..110, y   3..63

joint = halfA.union(halfB)
for xt in (-70.0, 0.0, 70.0):
    joint = joint.union(cq.Workplane("XY")
                        .box(BRK_W, 2 * GAP, BRK_T, centered=(True, True, False))
                        .translate((xt, 0, 0)))

result = joint