import cadquery as cq

# ---------------- parameters -------------------------------------
W, D, H     = 260.0, 180.0, 60.0     # overall envelope (X, Y, Z)
PLATE_T     = 6.0                    # top plate thickness
SIDE_T      = 6.0                    # side panel thickness
BACK_T      = 5.0                    # back panel thickness
FIL         = 3.0                    # general fillet radius
INNER_H     = H - PLATE_T            # 54 mm clear height under the shelf

SLOT_L      = 20.0                   # ventilation slot length (front-back)
SLOT_W      = 10.0                   # ventilation slot width
SLOT_PITCH  = 30.0                   # centre-to-centre slot spacing
N_SLOTS     = 7

NOTCH_W     = 40.0                   # rear cable notch width
NOTCH_H     = 40.0                   # rear cable notch height

# ---------------- one piece frame: block minus open cavity -------
solid = cq.Workplane("XY").box(W, D, H, centered=False)

cavity = (
    cq.Workplane("XY")
    .box(W - 2 * SIDE_T, D - BACK_T + 1.0, INNER_H + 1.0, centered=False)
    .translate((SIDE_T, BACK_T, -1.0))
)
frame = solid.cut(cavity)

# ---------------- 3 mm fillets on outer arrises ------------------
def outer_arris(e):
    bb = e.BoundingBox()
    c = e.Center()
    vertical = (bb.xlen < 1e-6) and (bb.ylen < 1e-6)
    if vertical and (abs(c.x) < 1e-6 or abs(c.x - W) < 1e-6):
        return True
    return abs(c.z - H) < 1e-6          # top perimeter edges

frame = frame.edges().filter(outer_arris).fillet(FIL)

# ---------------- rear centre cable notch ------------------------
notch = (
    cq.Workplane("XY")
    .box(NOTCH_W, BACK_T + 2.0, NOTCH_H + 1.0, centered=False)
    .translate((W / 2 - NOTCH_W / 2, -1.0, -1.0))
)
frame = frame.cut(notch)

# ---------------- ventilation slots in the top plate -------------
# slots run front-to-back (20 mm long), 30 mm centre-to-centre across the width
xs = [W / 2 + (i - (N_SLOTS - 1) / 2.0) * SLOT_PITCH for i in range(N_SLOTS)]
slots = None
for x in xs:
    s = (
        cq.Workplane("XY")
        .box(SLOT_W, SLOT_L, PLATE_T + 2.0, centered=False)
        .translate((x - SLOT_W / 2, D / 2 - SLOT_L / 2, INNER_H - 1.0))
    )
    slots = s if slots is None else slots.union(s)
frame = frame.cut(slots)

# report geometry sanity for the renderer
print("slots:", [round(x, 1) for x in xs])

result = frame.clean()