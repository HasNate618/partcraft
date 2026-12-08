import cadquery as cq

# Drawer insert for spice jars/tins
# Overall: 420 L x 300 W x 45 H, wall/floor 2.5 mm
# Six 65x65 bays in a 3-wide x 2-deep grid at the front-left;
# remaining rear/right floor left open for larger tins.
# 5 mm deep finger scallops in the front wall of each bay,
# 10 mm tall rear rail along the back edge.

L, W, H, t = 420.0, 300.0, 45.0, 2.5
bay = 65.0
scallop_r = 12.5          # scallop arc radius -> 20 mm wide notch
scallop_depth = 5.0       # vertical depth below top edge
rail_h = 10.0

# Outer shell with open top
outer = cq.Workplane("XY").box(L, W, H, centered=False)
cavity = cq.Workplane("XY").box(L - 2*t, W - 2*t, H - t, centered=False).translate((t, t, t))
tray = outer.cut(cavity)

# Bay block: 3 columns x 2 rows, flush with front-left corner
block_w = 3*bay + 4*t          # 205 mm across X
block_d = 2*bay + 3*t          # 137.5 mm across Y

parts = []
# Column partitions (2 of them), running front-to-back of the bay block
for x0 in (t + bay, 2*t + 2*bay):
    parts.append(cq.Workplane("XY").box(t, 2*bay + t, H - t, centered=False)
                 .translate((x0, t, t)))
# Row partition between front and rear bay rows
parts.append(cq.Workplane("XY").box(3*bay + 2*t, t, H - t, centered=False)
             .translate((t, t + bay, t)))
# Right side wall of the bay block
parts.append(cq.Workplane("XY").box(t, 2*bay + t, H - t, centered=False)
             .translate((2*t + 3*bay, t, t)))
# Back wall of the bay block
parts.append(cq.Workplane("XY").box(3*bay + 2*t, t, H - t, centered=False)
             .translate((t, 2*t + 2*bay, t)))
# Rear rail: 10 mm tall strip on top of the back wall
parts.append(cq.Workplane("XY").box(L, t, rail_h, centered=False)
             .translate((0, W - t, H)))

for p in parts:
    tray = tray.union(p)

# Finger scallops: circular notches, lowest point 5 mm below the top edge
cz = H - scallop_depth + scallop_r   # 52.5
centers_x = [t + bay/2, t + bay + t + bay/2, 2*t + 2*bay + bay/2]  # 35, 102.5, 170
for cx in centers_x:
    # front row: cut through the tray front wall
    c1 = cq.Solid.makeCylinder(scallop_r, t + 1.0, cq.Vector(cx, -0.5, cz), cq.Vector(0, 1, 0))
    tray = tray.cut(cq.Workplane(obj=c1))
    # rear row: cut through the row partition wall
    c2 = cq.Solid.makeCylinder(scallop_r, t + 1.0, cq.Vector(cx, t + bay - 0.5, cz), cq.Vector(0, 1, 0))
    tray = tray.cut(cq.Workplane(obj=c2))

result = tray