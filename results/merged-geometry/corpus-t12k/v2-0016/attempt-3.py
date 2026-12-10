import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
L = 100.0          # length, rear face (x=-50) to tip (x=+50)
W = 56.0           # width
H = 32.0           # height at rear
T = 4.0            # height at the thin tip
R_PLAN = 9.0       # plan-view corner radius
R_TOP = 5.0        # rounded rear top edge (hand grip)

alpha = math.degrees(math.atan2(H - T, L))   # slope angle
print("slope angle", alpha)

# ---------------- footprint prism (plan view) ----------------
foot = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H + 10)
    .translate((0, 0, -5))
)
foot = foot.edges("|Z").fillet(R_PLAN)

# ---------------- side profile wedge ----------------
# trapezoid in XZ, then rounded rear top
# trapezoid with a small chamfer eases the tip under the door
tip_ch = 1.5                                  # chamfer length in X
slope_z = lambda x: T - (H - T) * (x - L / 2) / L
prof = (
    cq.Workplane("XZ")
    .moveTo(-L / 2, 0)
    .lineTo(L / 2, 0)
    .lineTo(L / 2, T - 1.0)
    .lineTo(L / 2 - tip_ch, slope_z(L / 2 - tip_ch))
    .lineTo(-L / 2, H)
    .close()
)
wedge = prof.extrude(2 * W + 20).translate((0, W + 10, 0))  # spans Y -W-10 .. +W+10

body = wedge.intersect(foot)

# rounded (grip) rear top edge
rear_top = cq.selectors.BoxSelector(
    (-L / 2 - 0.5, -W / 2 - 0.5, H - 3.0), (-L / 2 + R_PLAN + 6.0, W / 2 + 0.5, H + 0.5)
)
body = body.edges(rear_top).fillet(R_TOP)

# ---------------- top grip grooves (transverse, on the slope) ----------------
sl = math.sqrt(L * L + (H - T) ** 2)
ux = L / sl          # along slope, downhill
uz = -(H - T) / sl
nx = (H - T) / sl     # outward normal of slope
nz = L / sl

grooves = None
for s in (22.0, 34.0, 46.0, 58.0, 70.0):
    px = -L / 2 + s * ux
    pz = H + s * uz
    depth = 1.2
    cx = px + nx * (5.0 - depth)
    cz = pz + nz * (5.0 - depth)
    g = (
        cq.Workplane("XY")
        .box(2.5, W + 20, 10.0)
        .rotate((0, 0, 0), (0, 1, 0), alpha)
        .translate((cx, 0, cz))
    )
    grooves = g if grooves is None else grooves.union(g)
body = body.cut(grooves)

# ---------------- underside anti-skid crosshatch ----------------
groove_w = 1.2
groove_d = 1.0
inset = 6.0
cuts = []
# grooves across the width (perpendicular to slide direction)
y_span = W - 2 * inset
x_pos = -L / 2 + inset + 5.0
while x_pos < L / 2 - inset - 2:
    cuts.append(
        cq.Workplane("XY").box(groove_w, y_span, 2 * groove_d).translate((x_pos, 0, 0))
    )
    x_pos += 5.0
# grooves along the length
x_span = L - 2 * inset
y_pos = -W / 2 + inset + 5.0
while y_pos < W / 2 - inset - 2:
    cuts.append(
        cq.Workplane("XY").box(x_span, groove_w, 2 * groove_d).translate((0, y_pos, 0))
    )
    y_pos += 5.0

for c in cuts:
    body = body.cut(c)

# ---------------- lanyard hole ----------------
body = body.cut(cq.Workplane("XZ").moveTo(-40, 18).circle(3.5).extrude(W + 40).translate((0, W / 2 + 20, 0)))

result = body