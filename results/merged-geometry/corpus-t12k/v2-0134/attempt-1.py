import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 84.0, 58.0, 12.0          # tray outer footprint and height
WALL, FLOOR = 4.0, 4.0              # wall thickness, floor thickness
R_OUT = 12.0                        # outer corner radius
R_IN = R_OUT - WALL                 # inner corner radius (constant wall)
POCKET_L, POCKET_W = L - 2 * WALL, W - 2 * WALL   # 76 x 50

POST_R, POST_Y = 6.5, 15.0          # cable wrap post
POST_TOP = 23.0                     # shaft top (before cap cone)
CAP_R, CAP_TOP = 10.0, 27.5         # cap flange, total height

SCOOP_R = 9.0                       # front finger / cable-exit scoop
SCOOP_Z = 17.0

# ---------------- tray body ----------------
body = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z").fillet(R_OUT)
)

pocket = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(POCKET_L, POCKET_W)
    .extrude(H)                      # generous, cut through the top
    .edges("|Z").fillet(R_IN)
)
body = body.cut(pocket)

# ---------------- front scoop (thumb access + cable exit) ----------------
# XZ workplane: local x -> global X, local y -> global Z, extrude along -Y
scoop = (
    cq.Workplane("XZ", origin=(0, -18, 0))
    .center(0, SCOOP_Z)
    .circle(SCOOP_R)
    .extrude(30)                     # y = -18 ... -48, only touches front wall
)
body = body.cut(scoop)

# ---------------- cable wrap post with overhang-safe cap ----------------
post = (
    cq.Workplane("XZ", origin=(0, POST_Y, 0))
    .moveTo(0, 0)
    .lineTo(POST_R, 0)
    .lineTo(POST_R, POST_TOP)
    .lineTo(CAP_R, CAP_TOP)          # ~42 deg from vertical -> self supporting
    .lineTo(0, CAP_TOP)
    .close()
    .revolve(360, (0, 0), (0, 1))    # about the vertical axis through (0, POST_Y)
)

result = body.union(post)

# keep it a single clean solid
result = result.clean()