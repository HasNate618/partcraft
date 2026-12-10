import cadquery as cq

# ---------------- parameters ----------------
W, D, H = 208.0, 164.0, 26.0      # overall width (X), depth (Y), height (Z)
WALL = 4.0                        # side wall thickness
SLAB = 10.0                       # base slab thickness (measured from bottom)
POCKET_D = 46.0                   # pocket diameter -> fits ~45 mm jars
POCKET_DEPTH = 6.0                # how deep the jars sit in the pockets
X_PITCH, Y_PITCH = 48.0, 50.0     # pocket grid pitch
ZB = -H / 2.0                     # bottom of tray
ZT = H / 2.0                      # top of tray
ZSLAB = ZB + SLAB                 # top face of base slab

# ---------------- body ----------------
tray = cq.Workplane("XY").box(W, D, H)               # z from -13 .. +13
tray = tray.edges("|Z").fillet(10.0)                 # rounded outer corners

# hollow out the interior, leaving wall ring + thick base slab
cav = (
    cq.Workplane("XY")
    .box(W - 2 * WALL, D - 2 * WALL, ZT + 1.0 - ZSLAB)
    .translate((0, 0, (ZSLAB + ZT + 1.0) / 2.0))
)
tray = tray.cut(cav)

# ---------------- jar pockets ----------------
xs = [-1.5 * X_PITCH, -0.5 * X_PITCH, 0.5 * X_PITCH, 1.5 * X_PITCH]
ys = [-Y_PITCH, 0.0, Y_PITCH]
tool = None
for y in ys:
    for x in xs:
        p = (
            cq.Workplane("XY")
            .circle(POCKET_D / 2.0)
            .extrude(POCKET_DEPTH + 1.5)
            .translate((x, y, ZSLAB - POCKET_DEPTH))
        )
        tool = p if tool is None else tool.union(p)
tray = tray.cut(tool)

# ---------------- tapered front (walls high at back, low at front) ----------------
z_back, z_front = ZT, ZB + SLAB + 8.0        # 16 mm wall at back, 8 mm above slab at front
m = (z_front - z_back) / D                   # slope of the cut line
y0, y1 = -D / 2.0 - 12.0, D / 2.0 + 12.0
p0 = (y0, z_back + m * (y0 + D / 2.0))
p1 = (y1, z_back + m * (y1 + D / 2.0))
rh = 70.0
wedge = (
    cq.Workplane("YZ")
    .polyline([p0, p1, (p1[0], rh), (p0[0], rh)])
    .close()
    .extrude(W + 40.0)
    .translate((-(W + 40.0) / 2.0, 0, 0))
)
tray = tray.cut(wedge)

# soften pocket rims so jars drop in easily
rim = tray.edges(cq.selectors.BoxSelector((-W, -D, ZSLAB - 1.5), (W, D, ZSLAB + 0.6)))
tray = tray.chamfer(0.8, rim)

result = tray