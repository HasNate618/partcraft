import cadquery as cq

# ---------- envelope (mm) ----------
W, D, H = 200.0, 90.0, 160.0
BASE_T, WALL_T = 8.0, 10.0
LIP_T, LIP_H = 10.0, 20.0
SLOT_W, PITCH, N_SLOTS = 5.0, 30.0, 5
FIL = 4.0
WIN_W, WIN_Z0, WIN_Z1 = 15.0, 45.0, 120.0

# ---------- tray: base + two side walls + front lip ----------
tray = cq.Workplane("XY").box(W, D, H, centered=False)
cavity = (
    cq.Workplane("XY")
    .box(W - 2 * WALL_T, D - LIP_T, H - BASE_T, centered=False)
    .translate((WALL_T, LIP_T, BASE_T))
)
tray = tray.cut(cavity)

# ---------- slot / divider layout (30 mm pitch, centred) ----------
slot_c = [W / 2 + (i - (N_SLOTS - 1) / 2.0) * PITCH for i in range(N_SLOTS)]
xs = [WALL_T]
for c in slot_c:
    xs += [c - SLOT_W / 2.0, c + SLOT_W / 2.0]
xs.append(W - WALL_T)
spans = [(xs[i], xs[i + 1]) for i in range(0, len(xs), 2)]

ribs = None
for x0, x1 in spans:
    r = (
        cq.Workplane("XY")
        .box(x1 - x0, D, H - BASE_T, centered=False)
        .translate((x0, 0.0, BASE_T))
    )
    ribs = r if ribs is None else ribs.union(r)

part = tray.union(ribs)

# ---------- arched ventilation windows through every divider ----------
for x0, x1 in spans:
    cx = (x0 + x1) / 2.0
    rr = WIN_W / 2.0
    win = (
        cq.Workplane("XZ")
        .moveTo(cx - rr, WIN_Z0)
        .lineTo(cx + rr, WIN_Z0)
        .lineTo(cx + rr, WIN_Z1)
        .threePointArc((cx, WIN_Z1 + rr), (cx - rr, WIN_Z1))
        .close()
        .extrude(100.0, both=True)
    )
    part = part.cut(win)

# ---------- 4 mm fillets: outer vertical corners + top rim ----------
def is_round_edge(e):
    c = e.Center()
    d = e.tangentAt(0.5)
    t = 0.6
    if abs(abs(d.z) - 1.0) < 0.02:                       # vertical corner edges
        if (abs(c.x) < t or abs(c.x - W) < t) and (abs(c.y) < t or abs(c.y - D) < t):
            return True
    if abs(c.z - H) < t:                                 # top rim edges
        if abs(c.x) < t or abs(c.x - W) < t or abs(c.y) < t or abs(c.y - D) < t:
            return True
    return False

part = part.edges().filter(is_round_edge).fillet(FIL)

result = part