import cadquery as cq

# ----------------------------------------------------------------------
#  Door wedge / door stop  -  keeps a door from slamming in a draught
# ----------------------------------------------------------------------
L       = 95.0     # length, front lip -> back heel
W_BACK  = 46.0     # width at the back
W_FRONT = 34.0     # width at the front lip (tapered sides)
H       = 26.0     # height at the back
T_LIP   = 1.6      # thickness of the leading lip
K       = 2.3      # concave (cradling) top profile exponent
NSEG    = 48       # polyline resolution of the concave top

TOP_GROOVE_T = [0.43 + i * 0.068 for i in range(6)]   # grip saw-cuts
BOT_GROOVE_X = [26.0, 40.0, 54.0, 68.0, 82.0]         # floor grip grooves

def surf(t):
    """height of the concave top surface at normalised length t"""
    return T_LIP + (H - T_LIP) * (t ** K)

# ---------------- side profile in the XZ plane ----------------
# x = 0 at the lip, z = 0 on the floor
pts = [(0.0, 0.0), (L, 0.0), (L, H)]
for i in range(NSEG - 1, -1, -1):
    t = i / NSEG
    pts.append((t * L, surf(t)))

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(W_BACK / 2.0, both=True)
)

# ---------------- taper the plan view (front narrower) ----------------
def side_cutter(sign):
    p = [
        (0.0, sign * W_FRONT / 2.0),
        (L,   sign * W_BACK / 2.0),
        (L,   sign * (W_BACK / 2.0 + 40.0)),
        (0.0, sign * (W_FRONT / 2.0 + 40.0)),
    ]
    return (
        cq.Workplane("XY")
        .polyline(p)
        .close()
        .extrude(H + 10.0)
        .translate((0, 0, -5.0))
    )

cutters = side_cutter(1).union(side_cutter(-1))

# ---------------- transverse saw-cuts on the slope ----------------
for t in TOP_GROOVE_T:
    x = t * L
    z = surf(t)
    cutters = cutters.union(
        cq.Workplane("XY")
        .box(3.0, W_BACK + 20.0, 8.0)
        .translate((x, 0.0, z - 1.6 + 4.0))
    )

# ---------------- grip grooves on the floor face ----------------
for x in BOT_GROOVE_X:
    cutters = cutters.union(
        cq.Workplane("XY")
        .box(2.5, W_BACK + 20.0, 8.0)
        .translate((x, 0.0, -1.0 + 4.0))
    )

body = body.cut(cutters)

# ---------------- soften the back top edge ----------------
body = body.edges("|Y").edges(">X").edges(">Z").fillet(3.0)

result = body