import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 400.0   # overall width  (X)
D        = 250.0   # overall depth  (Y)
H_REAR   = 110.0   # overall height, rear
H_FRONT  = 85.0    # top surface height at the front (= 70 opening + 15 top)
TOP_T    = 15.0    # top plate thickness (vertical)
SIDE_T   = 6.0     # side wall thickness
REAR_T   = 8.0     # rear wall thickness
OPEN_H   = 70.0    # clear height of the front opening (keyboard stowage)
CABLE_W  = 80.0    # rear cable gap width
CABLE_H  = 60.0    # rear cable gap height

SLOPE = (H_REAR - H_FRONT) / D          # 0.1  (5.7 deg rise)

# ---------------- outer wedge ----------------
outer = (
    cq.Workplane("YZ")
    .polyline([(0, 0), (D, 0), (D, H_REAR), (0, H_FRONT)])
    .close()
    .extrude(W / 2, both=True)
)

# ---------------- stowage cavity ----------------
# open to the front face and to the underside, closed by the 8 mm rear wall
y_in = D - REAR_T
z_in = H_FRONT - TOP_T + SLOPE * y_in                  # 94.2 under the top at the rear wall
cavity = (
    cq.Workplane("YZ")
    .polyline([(-2, -2), (y_in, -2), (y_in, z_in), (-2, OPEN_H - 2 * SLOPE)])
    .close()
    .extrude((W - 2 * SIDE_T) / 2, both=True)
)

part = outer.cut(cavity)

# ---------------- rear cable gap (80 mm wide notch through rear wall) ----------------
gap = (
    cq.Workplane("XY")
    .box(CABLE_W, REAR_T + 6, CABLE_H + 2)
    .translate((0, y_in + REAR_T / 2, (CABLE_H - 2) / 2))
)
part = part.cut(gap)

# ---------------- soften the wrist-side rim of the top plate ----------------
# front edge + the two sloping side edges (rear edge left sharp so the
# overall height stays exactly at 110 mm)
rim = part.faces(">Z").edges().filter(lambda e: e.Center().y < D - 2.0)
part = rim.fillet(5.0)

# ---------------- stick-on foot recesses under each side wall ----------------
for x in (-(W / 2 - SIDE_T / 2), W / 2 - SIDE_T / 2):
    for y in (25.0, D - 45.0):
        pad = (
            cq.Workplane("XY")
            .box(3.2, 20.0, 2.0)
            .translate((x, y, -1.0))
        )
        part = part.cut(pad)

result = part