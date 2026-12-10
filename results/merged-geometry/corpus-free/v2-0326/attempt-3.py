import cadquery as cq

# ---------------- parameters (mm) ----------------
T       = 2.5      # wall thickness
BASE    = 2.5      # floor thickness
W, D    = 160.0, 120.0
H_BACK  = 130.0    # height at the back (packets are ~120 mm tall)
H_FRONT = 60.0     # low front so packet labels stay visible
N_SLOTS = 5        # number of packet slots

# ---------------- outer blank with softened corners ----------------
blank = (
    cq.Workplane("XY")
    .box(W, D, H_BACK, centered=(True, True, False))
    .edges("|Z").fillet(8.0)
    .faces("<Z").edges().fillet(1.5)
)

# ---------------- inner cavity (open top) ----------------
cavity = (
    cq.Workplane("XY")
    .box(W - 2*T, D - 2*T, 400, centered=(True, True, False))
    .translate((0, 0, BASE))
)

body = blank.cut(cavity)

# ---------------- sloped top rim ----------------
# line through front top edge (y=-D/2, z=H_FRONT) and back top edge (y=+D/2, z=H_BACK)
m = (H_BACK - H_FRONT) / D
y0, y1 = -300.0, 300.0
z0 = H_FRONT + (y0 + D/2) * m
z1 = H_FRONT + (y1 + D/2) * m

wedge = (
    cq.Workplane("YZ")
    .polyline([(y0, z0), (y1, z1), (y1, z1 + 600.0), (y0, z0 + 600.0)])
    .close()
    .extrude(600.0)
    .translate((-300.0, 0, 0))
)

# ---------------- vertical dividers -> slots ----------------
slot = (W - 2*T - (N_SLOTS - 1) * T) / N_SLOTS          # clear slot width
x_start = -(W/2 - T)                                    # inner left wall
dividers = []
for i in range(1, N_SLOTS):
    xc = x_start + i * slot + (i - 0.5) * T
    plate = (
        cq.Workplane("XY")
        .box(T, D - 2*T, 400, centered=(True, True, False))
        .translate((xc, 0, BASE))
        .intersect(cavity)
    )
    # rounded lightening window through the divider
    window = (
        cq.Workplane("YZ", origin=(0, 0, 44.0))
        .rect(76.0, 44.0)
        .extrude(20.0)
        .translate((-10.0, 0, 0))
        .edges("|X").fillet(10.0)
        .translate((xc, 0, 0))
    )
    dividers.append(plate.cut(window))

result = body
for d in dividers:
    result = result.union(d)
result = result.cut(wedge).clean()