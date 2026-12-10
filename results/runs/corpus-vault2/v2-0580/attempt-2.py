import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 200.0, 140.0, 50.0      # outer footprint and height
T = 3.0                           # wall + floor thickness
R_OUT = 12.0                      # outer vertical corner radius
R_IN = R_OUT - T                  # inner vertical corner radius
FLOOR_F = 3.0                     # fillet where interior floor meets walls
BOT_F = 2.0                       # fillet on outer bottom edge
RIM_F = 1.0                       # fillet on the top rim
DIV_H = 42.0                      # divider height (8 mm below the rim)
DIV_T = 3.0                       # divider thickness
DIV_F = 1.2                       # divider top-edge fillet

IL, IW = L - 2.0 * T, W - 2.0 * T          # interior 194 x 134

# ---------------- outer shell ----------------
shell = cq.Workplane("XY").rect(L, W).extrude(H)
shell = shell.edges("|Z").fillet(R_OUT)
shell = shell.faces("<Z").edges().fillet(BOT_F)

# ---------------- cavity (open top, rounded inner corners, filleted floor) ----
cavity = (
    cq.Workplane("XY")
    .workplane(offset=T)
    .rect(IL, IW)
    .extrude(H + 10.0 - T)
)
cavity = cavity.edges("|Z").fillet(R_IN)
cavity = cavity.faces("<Z").edges().fillet(FLOOR_F)

tray = shell.cut(cavity)
tray = tray.faces(">Z").edges().fillet(RIM_F)

# ---------------- dividers ----------------
def divider(cx, cy, dx, dy, dz):
    d = (
        cq.Workplane("XY")
        .center(cx, cy)
        .box(dx, dy, dz, centered=(True, True, False))
    )
    return d.faces(">Z").edges().fillet(DIV_F)

# long divider parallel to Y, wall to wall, 12 mm right of centre
X1 = 12.0
d1 = divider(X1, 0.0, DIV_T, IW + 2.0 * (T - 1.0), DIV_H)

# cross divider splitting the right-hand bay in two (parallel to X)
x0 = X1                       # overlaps d1 for a clean union
x1 = IL / 2.0 + (T - 1.0)     # runs into the right wall
d2 = divider((x0 + x1) / 2.0, 0.0, x1 - x0, DIV_T, DIV_H)

tray = tray.union(d1).union(d2)

result = tray