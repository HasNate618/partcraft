import cadquery as cq

# ----------------------------------------------------------------------
# 25 mm pipe clamp - two matching halves, 3 mm living-hinge web, M5 bolt
# ----------------------------------------------------------------------
PIPE_OD = 25.0                 # pipe outside diameter
WALL    = 4.0                  # clamp wall thickness
RI      = PIPE_OD / 2.0        # 12.50  bore radius
RO      = RI + WALL            # 16.50  clamp outside radius
L       = 60.0                 # length along the pipe axis (X)
WEB_T   = 3.0                  # hinge web thickness = clamping slot width
FL_T    = 4.0                  # bolt flange thickness (each half)
FL_OUT  = 30.0                 # flange outer face, distance from pipe axis
BOLT_D  = 6.0                  # bolt clearance hole for M5
BOLT_Y  = 23.0                 # bolt axis distance from pipe axis
BOLT_X  = 21.0                 # bolt position, off mid-length

# --- tube: 25 mm bore + 4 mm wall, axis along X ------------------------
body = (
    cq.Workplane("YZ")
    .circle(RO)
    .circle(RI)
    .extrude(L / 2.0, both=True)
)

# --- two matching bolt flanges (mirror images about Z=0) ---------------
fl_y_len = FL_OUT - RI                 # 17.5 radial length of flange
fl_y_mid = -(RI + FL_OUT) / 2.0        # -21.25
fl_z_mid = WEB_T / 2.0 + FL_T / 2.0    # +3.5

for s in (1, -1):
    fl = cq.Workplane("XY").box(L, fl_y_len, FL_T)
    fl = fl.translate((0, fl_y_mid, s * fl_z_mid))
    body = body.union(fl)

# --- split slot: forms the 3 mm clamping gap, leaves the 3 mm hinge web
#     (material removed for y < 0 only, so the +Y wall stays as the web)
slot = cq.Workplane("XY").box(2 * L, 40.0, WEB_T).translate((0, -20.0, 0))
body = body.cut(slot)

# --- 6 mm bolt holes at each end, straight through both flanges -------
for x in (-BOLT_X, BOLT_X):
    hole = (
        cq.Workplane("XY")
        .center(x, -BOLT_Y)
        .circle(BOLT_D / 2.0)
        .extrude(10.0, both=True)
    )
    body = body.cut(hole)

# --- 45 deg lead-in chamfer on the bore, both ends --------------------
for x_end, d in ((L / 2.0, -1.0), (-L / 2.0, 1.0)):
    cone = cq.Solid.makeCone(
        RI,
        RI + 1.0,
        1.0,
        pnt=cq.Vector(x_end - d, 0, 0),
        dir=cq.Vector(d, 0, 0),
    )
    body = body.cut(cone)

result = body