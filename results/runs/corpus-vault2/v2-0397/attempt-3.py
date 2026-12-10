import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W       = 200.0    # overall width  (Y)
D       = 200.0    # overall depth  (X)
T_BASE  = 3.0      # base plate thickness
T_SIDE  = 6.0      # side wall thickness
T_LIP   = 8.0      # front lip wall thickness
T_BACK  = 6.0      # back wall thickness
H_LIP   = 59.0     # height of the lip top
H_BACK  = 113.0    # height of the back edge
Z_REST  = 45.0     # rest surface height at the lip
RIB_T   = 4.0
RIB_Y   = (67.0, 133.0)

m = (H_BACK - Z_REST) / (D - T_LIP)          # rest surface slope (~19.5 deg)
def topz(x):
    return Z_REST + (x - T_LIP) * m


def prism(pts, y0, y1):
    """Extrude an XZ polygon (x = depth, y = height) along +Y from y0 to y1."""
    return (cq.Workplane("XY").polyline(pts).close()
            .extrude(y1 - y0)
            .rotate((0, 0, 0), (1, 0, 0), 90)
            .translate((0, y1, 0)))


def rslot_x(yc, zc, length, height, x0, x1):
    """Rounded-end slot through a wall whose normal is X. length along Y."""
    r = height / 2.0
    body = (cq.Workplane("XY")
            .box(x1 - x0, length - height, height, centered=False)
            .translate((x0, yc - (length - height) / 2.0, zc - r)))
    cyl = (cq.Workplane("YZ").circle(r).extrude(x1 - x0)
           .translate((x0, yc - (length - height) / 2.0, zc)))
    cyl2 = (cq.Workplane("YZ").circle(r).extrude(x1 - x0)
            .translate((x0, yc + (length - height) / 2.0, zc)))
    return body.union(cyl).union(cyl2)


def rslot_z(xc, yc, length, width, z0, z1):
    """Rounded-end slot through a horizontal plate. length along X."""
    r = width / 2.0
    body = (cq.Workplane("XY")
            .box(length - width, width, z1 - z0, centered=False)
            .translate((xc - (length - width) / 2.0, yc - r, z0)))
    cyl = (cq.Workplane("XY").circle(r).extrude(z1 - z0)
           .translate((xc - (length - width) / 2.0, yc, z0)))
    cyl2 = (cq.Workplane("XY").circle(r).extrude(z1 - z0)
            .translate((xc + (length - width) / 2.0, yc, z0)))
    return body.union(cyl).union(cyl2)


# ---------------- shell ----------------
outer = [(0, 0), (D, 0), (D, H_BACK), (T_LIP, Z_REST), (T_LIP, H_LIP), (0, H_LIP)]
result = prism(outer, 0, W)

x_back = D - T_BACK
cav = [(T_LIP, T_BASE), (x_back, T_BASE), (x_back, topz(x_back)), (T_LIP, Z_REST)]
result = result.cut(prism(cav, T_SIDE, W - T_SIDE))

# internal ribs: support the laptop deck and stiffen the shell
rib = [(T_LIP - 1, T_BASE - 1), (x_back + 1, T_BASE - 1),
       (x_back + 1, topz(x_back + 1)), (T_LIP - 1, topz(T_LIP - 1))]
for yc in RIB_Y:
    result = result.union(prism(rib, yc - RIB_T / 2, yc + RIB_T / 2))

# ---------------- lightening ----------------
# side walls: sloped window with a 12 mm border
o = 12.0
dz = o / math.cos(math.atan(m))
side_hole = [(o, o), (D - o, o), (D - o, topz(D - o) - dz), (o, topz(o) - dz)]
result = result.cut(prism(side_hole, -1, T_SIDE + 1))
result = result.cut(prism(side_hole, W - T_SIDE - 1, W + 1))

# ribs: window with a 10 mm border
o = 10.0
dz = o / math.cos(math.atan(m))
rib_hole = [(T_LIP + o, T_BASE + o), (x_back - o, T_BASE + o),
            (x_back - o, topz(x_back - o) - dz), (T_LIP + o, topz(T_LIP + o) - dz)]
for yc in RIB_Y:
    result = result.cut(prism(rib_hole, yc - RIB_T / 2 - 1, yc + RIB_T / 2 + 1))

# front lip: row of vent slots
for yc in (40.0, 80.0, 120.0, 160.0):
    result = result.cut(rslot_x(yc, 30.0, 26.0, 14.0, -1.0, T_LIP + 1))

# back wall: 3 x 2 vent slots, kept clear of the ribs
for yc in (35.0, 100.0, 165.0):
    for zc in (32.0, 76.0):
        result = result.cut(rslot_x(yc, zc, 44.0, 20.0, x_back - 1, D + 1))

# base plate: three long slots
for yc in (35.0, 100.0, 165.0):
    result = result.cut(rslot_z(D / 2, yc, 130.0, 44.0, -1.0, T_BASE + 1))

result = result.clean()

b = result.val().BoundingBox()
print("bbox x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f" %
      (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax))
print("volume cm3 = %.1f" % (result.val().Volume() / 1000.0))