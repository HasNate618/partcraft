import cadquery as cq

# ---- Wall-mount thermostat enclosure ----
# Overall: 85 x 85 mm square, 22 mm deep (rear body 16 mm + front lid 6 mm)
# Rear plate: 4x countersunk screw holes on 70 mm square pattern
# Interior: 2x 5 mm dia standoffs (6 mm tall, 2.2 mm pilot) for a 38x38 sensor board,
#           pair spaced 38 mm apart, offset 10 mm from centre in X
# Front lid: 62 x 32 mm OLED window, locating lip
# Gasket groove: 0.8 mm wide x 0.8 mm deep ring in the lid-seam rim

OUT = 85.0          # outer square size
DEPTH = 22.0        # total depth
BODY_H = 16.0       # rear body height
LID_H = DEPTH - BODY_H  # 6 mm lid
WALL = 2.5          # wall / rear plate thickness
CAV = OUT - 2*WALL  # 80 mm cavity square

# ---------- rear body ----------
body = cq.Workplane("XY").box(OUT, OUT, BODY_H, centered=(True, True, False))
# cavity, open at front (top of body)
body = body.cut(
    cq.Workplane("XY", origin=(0, 0, WALL)).box(CAV, CAV, BODY_H, centered=(True, True, False))
)

# gasket groove: 0.8 wide x 0.8 deep, centred in the 2.5 mm rim (top face of body)
groove_w = 0.8
groove_d = 0.8
g_out = OUT - 2*((WALL - groove_w)/2)   # 83.3 outer edge of groove
g_in = g_out - 2*groove_w               # 81.7 inner edge of groove
ring = (
    cq.Workplane("XY", origin=(0, 0, BODY_H - groove_d))
    .box(g_out, g_out, groove_d + 0.1, centered=(True, True, False))
    .cut(
        cq.Workplane("XY", origin=(0, 0, BODY_H - groove_d - 0.1))
        .box(g_in, g_in, groove_d + 0.3, centered=(True, True, False))
    )
)
body = body.cut(ring)

# four countersunk screw holes, 70 mm square pattern, through the 2.5 mm rear plate
# through-hole dia 3.4, csk dia 6.5, 90 deg included angle (cone depth 1.55)
screw_pts = [(35, 35), (-35, 35), (35, -35), (-35, -35)]
for x, y in screw_pts:
    thru = cq.Solid.makeCylinder(1.7, WALL + 0.2, cq.Vector(x, y, -0.1), cq.Vector(0, 0, 1))
    csk = cq.Solid.makeCone(3.25, 1.7, 1.55, cq.Vector(x, y, 0), cq.Vector(0, 0, 1))
    body = body.cut(thru).cut(csk)

# two standoffs: 5 mm dia, 6 mm tall, 2.2 mm pilot hole 5 mm deep
# 38 mm apart in Y, offset 10 mm in X from centre (sensor board 38x38)
so_h = 6.0
so_pts = [(10, 19), (10, -19)]
for x, y in so_pts:
    post = cq.Solid.makeCylinder(2.5, so_h, cq.Vector(x, y, WALL), cq.Vector(0, 0, 1))
    body = body.union(post)
for x, y in so_pts:
    pilot = cq.Solid.makeCylinder(1.1, 5.1, cq.Vector(x, y, WALL + so_h - 5.0), cq.Vector(0, 0, 1))
    body = body.cut(pilot)

# ---------- front lid ----------
lid = cq.Workplane("XY", origin=(0, 0, BODY_H)).box(OUT, OUT, LID_H, centered=(True, True, False))
# locating lip that drops into the cavity with 0.2 mm clearance per side
lip = (
    cq.Workplane("XY", origin=(0, 0, BODY_H - 2.0))
    .box(CAV - 0.4, CAV - 0.4, 2.0, centered=(True, True, False))
)
lid = lid.union(lip)
# 62 x 32 OLED window through the front face, centred
lid = lid.cut(
    cq.Workplane("XY", origin=(0, 0, BODY_H - 2.5)).box(62, 32, LID_H + 3, centered=(True, True, False))
)

result = body.union(lid)