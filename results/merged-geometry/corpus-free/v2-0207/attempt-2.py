import cadquery as cq

# ---- overall envelope (mm) ----
W, D, H = 180.0, 120.0, 22.0     # X, Y, Z
T = 2.4                          # wall thickness
BASE = 2.4                       # floor thickness
R_OUT = 10.0                     # outer corner radius
R_IN = 7.6                       # inner corner radius (R_OUT - T, uniform wall)
DT = 2.0                         # divider thickness
DTOP = 19.0                      # divider top height (3 mm below rim)

dh = DTOP - BASE
Wi = W - 2.0 * T                 # inner width in X
Di = D - 2.0 * T                 # inner depth in Y

# ---- outer shell ----
body = cq.Workplane("XY").rect(W, D).extrude(H).edges("|Z").fillet(R_OUT)

# ---- cavity ----
cavity = (
    cq.Workplane("XY")
    .workplane(offset=BASE)
    .rect(Wi, Di)
    .extrude(H - BASE + 2.0)
    .edges("|Z")
    .fillet(R_IN)
)

tray = body.cut(cavity)


def slab(x0, x1, y0, y1):
    """Divider slab from (x0,y0) to (x1,y1), sitting on the floor."""
    return (
        cq.Workplane("XY")
        .box(x1 - x0, y1 - y0, dh)
        .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, BASE + dh / 2.0))
    )


dividers = []

# --- longitudinal divider: long channel along the back edge (y 39..58) ---
dividers.append(slab(-W / 2, W / 2, 37.0, 39.0))

# --- second longitudinal divider: middle band (y -11..37) / front band (y -58..-13) ---
dividers.append(slab(-W / 2, W / 2, -13.0, -11.0))

# --- middle band: 3 medium pockets ---
for xc in (-30.0, 30.0):
    dividers.append(slab(xc - DT / 2, xc + DT / 2, -13.0, 39.0))

# --- front band: 6 small pockets ---
for k in range(1, 6):
    xc = -Wi / 2.0 + k * (Wi / 6.0)
    dividers.append(slab(xc - DT / 2, xc + DT / 2, -58.5, -11.0))

for b in dividers:
    tray = tray.union(b)

# ---- soften rim and floor edges ----
tray = tray.edges(">Z").chamfer(0.6)
tray = tray.edges("<Z").chamfer(0.8)

result = tray