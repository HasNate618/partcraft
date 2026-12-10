import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W       = 200.0   # width across the travel direction
L       = 130.0   # overall length along the travel direction
H       = 15.0    # top height (bridges rug edges up to ~15 mm)
TOE     = 1.2     # leading-edge thickness
PLAT    = 30.0    # flat landing at the far end (butts against the rug)
RUN     = L - PLAT
R_PLAN  = 15.0    # plan-view corner radius
GW      = 3.5     # traction groove width
GD      = 1.2     # traction groove depth
GROOVE_X = [22.0, 34.0, 46.0, 58.0, 70.0, 82.0]

# ---------------- base block ----------------
block = (
    cq.Workplane("XY")
    .rect(L, W, centered=False)
    .extrude(H)
    .edges("|Z")
    .fillet(R_PLAN)
)

# ---------------- wedge cut (gentle ~7.9 deg incline) ----------------
ang = math.atan2(H - TOE, RUN)
cutter = (
    cq.Workplane("XZ")
    .moveTo(-5.0, TOE - 5.0 * math.tan(ang))
    .lineTo(RUN, H)
    .lineTo(RUN, H + 10.0)
    .lineTo(-5.0, H + 10.0)
    .close()
    .extrude(W, both=True)
)
ramp = block.cut(cutter)

# ---------------- transverse traction grooves ----------------
for xc in GROOVE_X:
    zc = TOE + (H - TOE) * xc / RUN
    tool = (
        cq.Workplane("XY")
        .box(GW, W + 20.0, 20.0)
        .translate((xc, W / 2.0, zc - GD + 10.0))
    )
    ramp = ramp.cut(tool)

# ---------------- centre the part on the origin ----------------
result = ramp.val().translate(cq.Vector(-L / 2.0, -W / 2.0, 0.0))