import cadquery as cq

# ---------------- parameters (mm) ----------------
W = 200.0        # overall width  (X)
T = 6.0          # wall / side-panel thickness
STEP = 52.0      # depth of each jar bay (Y)
LIP = 32.0       # retaining lip height above each shelf
Z_BASE = 6.0     # top of base slab  (tier 1 shelf)
Z2 = 50.0        # tier 2 shelf height
Z3 = 94.0        # tier 3 shelf height
H = Z3 + LIP     # overall height = 126

# Y stations
y0 = 0.0
y1 = y0 + T             # 6    back of front lip
y2 = y1 + STEP          # 58   riser 1 front face
y3 = y2 + T             # 64   tier 2 shelf front
y4 = y3 + STEP          # 116  riser 2 front face
y5 = y4 + T             # 122  tier 3 shelf front
y6 = y5 + STEP          # 174  back wall front face
y7 = y6 + T             # 180  back face
D = y7

# side panel profile in the YZ plane (Y, Z)
pts = [
    (y0, 0.0), (y7, 0.0), (y7, H), (y6, H), (y6, Z3),
    (y5, Z3), (y5, H), (y4, H), (y4, Z2), (y3, Z2),
    (y3, Z2 + LIP), (y2, Z2 + LIP), (y2, Z_BASE), (y1, Z_BASE),
    (y1, LIP), (y0, LIP),
]

rack = cq.Workplane("YZ").polyline(pts).close().extrude(W)


def block(x0, ya, z0, x1, yb, z1):
    return (
        cq.Workplane("XY")
        .box(x1 - x0, yb - ya, z1 - z0, centered=False)
        .translate((x0, ya, z0))
    )


# hollow the middle out between the two side panels
for (ya, yb, z) in [(y1, y2, Z_BASE), (y3, y4, Z2), (y5, y6, Z3)]:
    rack = rack.cut(block(T, ya, z, W - T, yb, H + 5))
# open the space under the upper two shelves (keeps them bridge-printable)
for (ya, yb, z) in [(y3, y4, Z2 - T), (y5, y6, Z3 - T)]:
    rack = rack.cut(block(T, ya, -1.0, W - T, yb, z))

# round the four outer vertical corners first, on the clean prism
corners = rack.edges("|Z").filter(
    lambda e: (abs(e.Center().x) < 0.01 or abs(e.Center().x - W) < 0.01)
    and (abs(e.Center().y) < 0.01 or abs(e.Center().y - D) < 0.01)
)
rack = corners.fillet(4.0)

# soften stair nosings and wall tops
zlev = (Z_BASE, LIP, Z2, Z2 + LIP, Z3, H)
xedges = rack.edges("|X").filter(
    lambda e: any(abs(e.Center().z - z) < 0.01 for z in zlev)
)
rack = xedges.fillet(2.0)

result = rack