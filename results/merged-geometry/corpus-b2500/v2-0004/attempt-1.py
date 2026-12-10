import cadquery as cq

# ---------------- parameters (mm) ----------------
L       = 140.0   # overall length along X (incline + landing plateau)
W       = 220.0   # width along Y (covers wheel track of most robots)
H       = 13.0    # plateau height = rug thickness + 1 mm margin
LIP     = 10.0    # flat landing plateau that sits on the rug
TIP     = 1.2     # thickness of the thin entry lip (easy roll-on)
SLOPE   = L - LIP # 130 mm run of the incline
GROOVE_W = 1.2
GROOVE_D = 0.8

# ---- side profile in the XZ plane ----
pts = [(0.0, 0.0), (L, 0.0), (L, H), (SLOPE, H), (0.0, TIP)]

ramp = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(W / 2.0, both=True)
)

# ---- anti-slip grooves across the slope (vertical-walled slots) ----
def zsurf(x):
    return TIP + (H - TIP) / SLOPE * x

for x0 in (22.0, 47.0, 72.0, 97.0, 122.0):
    zt = zsurf(x0) - GROOVE_D
    cutter = cq.Workplane("XY").box(GROOVE_W, W + 20.0, 30.0).translate((x0, 0, zt - 15.0))
    ramp = ramp.cut(cutter)

result = ramp