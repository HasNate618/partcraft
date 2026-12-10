import cadquery as cq

# ---------------- parameters ----------------
W, D, H = 230.0, 150.0, 72.0     # footprint + back height
H_FRONT = 30.0                   # front (low) end height
T = 2.5                          # wall / divider thickness
B = 2.5                          # base thickness
N_SLOT = 4                       # number of packet slots (front -> back)
R_CORNER = 6.0                   # outer vertical corner radius
R_NOTCH = 9.0                    # finger-scoop radius

SLOPE = (H - H_FRONT) / D


def ramp_z(y):
    return H_FRONT + SLOPE * y


# ---------------- outer shell ----------------
body = cq.Workplane("XY").box(W, D, H, centered=False).edges("|Z").fillet(R_CORNER)

# hollow out (open top)
body = body.cut(
    cq.Workplane("XY").box(W - 2 * T, D - 2 * T, H, centered=False).translate((T, T, B))
)

# ---------------- internal dividers ----------------
span = (D - 2 * T) - (N_SLOT - 1) * T
sw = span / N_SLOT
div_y = []
for i in range(1, N_SLOT):
    y0 = T + i * sw + (i - 1) * T
    div_y.append(y0)
    d = cq.Workplane("XY").box(W, T, H, centered=False).translate((0.0, y0, B))
    body = body.union(d)

# ---------------- sloped rim (stepped reveal, front low -> back high) ----------------
wedge = (
    cq.Workplane("YZ")
    .polyline([(0.0, H_FRONT), (D, H), (D, H + 40.0), (0.0, H + 40.0)])
    .close()
    .extrude(W)
)
body = body.cut(wedge)


# ---------------- finger scoops ----------------
def scoop(xc, y0, y1, ztop, r=R_NOTCH):
    cyl = cq.Solid.makeCylinder(r, y1 - y0, cq.Vector(xc, y0, ztop), cq.Vector(0, 1, 0))
    return cq.Workplane(obj=cyl)


body = body.cut(scoop(W / 2.0, -1.0, T + 1.0, H_FRONT))
for y0 in div_y:
    yc = y0 + T / 2.0
    body = body.cut(scoop(W / 2.0, y0 - 1.0, y0 + T + 1.0, ramp_z(yc)))

result = body