import cadquery as cq

# ---------------- parameters (mm) ----------------
W       = 200.0   # overall width  (X)
D       = 90.0    # overall depth  (Y)
H       = 160.0   # overall height (Z)
BASE_T  = 8.0     # base plate thickness
WALL_T  = 10.0    # side wall thickness
LIP_T   = 10.0    # front lip thickness
LIP_H   = 20.0    # front lip height (from the print bed)
SLOT_W  = 5.0     # slot width
PITCH   = 30.0    # slot centre-to-centre spacing
N_SLOTS = 5
RIB_TOP = 80.0    # z of the rib top faces
RIB_Y0  = -30.0   # rib front face (just behind the lip)
RIB_Y1  =  D / 2.0
R_FIL   = 4.0     # fillet radius


def box_at(l, w, h, cx, cy, z0):
    """Axis aligned box centred in XY at (cx, cy), sitting on z0."""
    return (cq.Workplane("XY")
            .box(l, w, h, centered=True)
            .translate(cq.Vector(cx, cy, z0 + h / 2.0)))


# ---------------- shell: base plate + two side walls ----------------
part = box_at(W, D, H, 0, 0, 0)
cav = box_at(W - 2 * WALL_T, D, H - BASE_T, 0, 0, BASE_T)
part = part.cut(cav)

# ---------------- front lip (20 mm tall retaining wall) ----------------
part = part.union(box_at(W - 2 * WALL_T, LIP_T, LIP_H, 0, -D / 2 + LIP_T / 2.0, 0))

# ---------------- ribs -> five 5 mm slots on 30 mm pitch ----------------
centres = [(i - (N_SLOTS - 1) / 2.0) * PITCH for i in range(N_SLOTS)]
xs = [-W / 2 + WALL_T]
for c in centres:
    xs += [c - SLOT_W / 2.0, c + SLOT_W / 2.0]
xs += [W / 2 - WALL_T]
for i in range(0, len(xs), 2):
    x0, x1 = xs[i], xs[i + 1]
    part = part.union(box_at(x1 - x0, RIB_Y1 - RIB_Y0, RIB_TOP - BASE_T,
                             (x0 + x1) / 2.0, (RIB_Y0 + RIB_Y1) / 2.0, BASE_T))

# ---------------- 4 mm fillets ----------------
# outer vertical corners + side-wall top rims (one op -> clean corner blends)
corner_edges = part.edges("|Z").filter(lambda e: abs(e.Center().x) > W / 2 - 1.0)
top_edges = part.faces(">Z").edges()
part = part.fillet(R_FIL, list(corner_edges.all()) + list(top_edges.all()))

# long top edges of the front lip
lip_edges = part.edges().filter(
    lambda e: abs(e.center().z - LIP_H) < 1e-6 and e.Length() > 50.0)
part = part.fillet(R_FIL, lip_edges)

# top edges of the slot ribs
rib_edges = part.edges().filter(lambda e: abs(e.center().z - RIB_TOP) < 1e-6)
part = part.fillet(R_FIL, rib_edges)

result = part