import cadquery as cq

L = 220.0          # length (remotes lie along X)
D = 120.0          # depth (front to back)
H_FRONT = 20.0     # low front rim
H_BACK = 44.0      # tall back rim
WALL = 3.0
FLOOR = 3.0
R_CORNER = 12.0
DIV_T = 3.0
SLOPE = (H_BACK - H_FRONT) / D


def rim_z(y):
    return H_FRONT + SLOPE * y


# ---- outer block, rounded plan corners ----
outer = (
    cq.Workplane("XY")
    .moveTo(L / 2, D / 2)
    .rect(L, D)
    .extrude(H_BACK + 8)
    .edges("|Z")
    .fillet(R_CORNER)
)

# ---- sloped rim: low at the front, tall at the back ----
y0, y1 = -25.0, D + 25.0
rimcut = (
    cq.Workplane("YZ")
    .polyline([(y0, rim_z(y0)), (y1, rim_z(y1)), (y1, 100.0), (y0, 100.0)])
    .close()
    .extrude(L + 60)
    .translate((-30, 0, 0))
)
outer = outer.cut(rimcut)

# ---- hollow out floor + walls ----
cavity = (
    cq.Workplane("XY")
    .box(L - 2 * WALL, D - 2 * WALL, 70, centered=True)
    .translate((L / 2, D / 2, FLOOR + 35))
)
tray = outer.cut(cavity)

# ---- lengthwise divider -> two remote bays ----
div = (
    cq.Workplane("XY")
    .box(L - 2 * WALL + 4, DIV_T, 90, centered=True)
    .translate((L / 2, D / 2, 45))
    .intersect(outer)
)
tray = tray.union(div)

# ---- finger scallops in the low front wall ----
for x0 in (L * 0.25, L * 0.75):
    cyl = cq.Solid.makeCylinder(
        10.0, 26.0, cq.Vector(x0, -8.0, H_FRONT), cq.Vector(0, 1, 0)
    )
    tray = tray.cut(cq.Workplane("XY").add(cyl))

# ---- soften the bottom edge ----
tray = tray.edges("<Z").fillet(1.2)

result = tray