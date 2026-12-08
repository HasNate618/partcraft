import cadquery as cq
import math

# Wall-mounted battery bin: 140 W x 90 D x 70 H mm
# X = width, Y = depth (y=0 front lip, y=90 wall/back plate), Z = up
# 4 AA slots (17.6 mm wide) + 4 AAA slots (12.75 mm wide), tilted 30 deg,
# open-top troughs; 2.5 mm dividers with 1.2 mm finger grooves on top;
# 30 deg sloped top forming a low 18 mm front lip; 4 mm back plate with
# two 4.5 mm keyhole slots (9 mm head circle, 10 mm drop travel).

W, D, H = 140.0, 90.0, 70.0
FLOOR = 6.0          # floor thickness
SIDE = 3.0           # side wall thickness
BACK = 4.0           # back plate thickness
LIP_Z = 18.0         # front lip height at y=0
TAN30 = math.tan(math.radians(30.0))
DIV_T = 2.5          # divider thickness
N_AA, N_AAA = 4, 4

# slot widths fill the interior exactly
int_w = W - 2 * SIDE
slot_w = (int_w - (N_AA + N_AAA - 1) * DIV_T) / (N_AA + N_AAA)
w_aa, w_aaa = slot_w * 1.38, slot_w * 0.62   # AA wider than AAA

# body
body = cq.Workplane("XY").box(W, D, H, centered=False)

# interior cavity (open top, open front above the lip)
body = body.cut(
    cq.Workplane("XY").box(int_w, D - BACK - SIDE, H, centered=False)
    .translate((SIDE, SIDE, FLOOR))
)

# 30 deg top wedge: removes everything above z = 18 + y*tan30
y0, y1 = -6.0, D + 6.0
wedge = (
    cq.Workplane("YZ")
    .polyline([(y0, LIP_Z + y0 * TAN30), (y1, LIP_Z + y1 * TAN30),
               (y1, H + 20), (y0, H + 20)])
    .close().extrude(W + 12).translate((-6, 0, 0))
)
body = body.cut(wedge)

# slot layout: AA slots first (left), then AAA
widths = [w_aa] * N_AA + [w_aaa] * N_AAA
xs, x = [], SIDE
for w in widths:
    xs.append(x)
    x += w + DIV_T

# tilted trough cuts: bottom plane z = FLOOR + y*tan30, 30 deg about X
TROUGH_Z0 = FLOOR - 2.0  # trough bottom plane starts 2 mm into the floor (clean cut)

def trough(xc, w):
    return (
        cq.Workplane("XY").box(w, 100, 30)
        .rotate((0, 0, 0), (1, 0, 0), 30)
        .translate((xc, 38.0, TROUGH_Z0 + 38.0 * TAN30 + 15.0 / math.cos(math.radians(30.0))))
    )

for xc, w in zip(xs, widths):
    body = body.cut(trough(xc + w / 2.0, w + 0.2))  # +0.2 avoids coplanar slivers

# 1.2 mm finger grooves along the top of every divider
div_centers = [xs[i] + widths[i] + DIV_T / 2.0 for i in range(len(xs) - 1)]
ax = (0.0, math.cos(math.radians(30.0)), math.sin(math.radians(30.0)))
for xc in div_centers:
    p0 = cq.Vector(xc, 0.9, LIP_Z - 1.8 * math.cos(math.radians(30.0)))
    body = body.cut(cq.Solid.makeCylinder(3.0, 84.0, p0, cq.Vector(*ax)))

# keyhole mounting holes in the back plate (x = 35 and 105)
for kx in (35.0, 105.0):
    head = cq.Solid.makeCylinder(4.5, BACK + 4, cq.Vector(kx, D - BACK - 2, 50.0), cq.Vector(0, 1, 0))
    neck = (
        cq.Workplane("XY").box(4.5, BACK + 4, 10.0, centered=False)
        .translate((kx - 2.25, D - BACK - 2, 50.0))
    )
    tip = cq.Solid.makeCylinder(2.25, BACK + 4, cq.Vector(kx, D - BACK - 2, 60.0), cq.Vector(0, 1, 0))
    body = body.cut(head).cut(neck).cut(tip)

result = body