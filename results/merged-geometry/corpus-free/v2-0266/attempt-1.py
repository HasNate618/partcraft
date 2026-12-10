import cadquery as cq

L, W, H = 200.0, 120.0, 45.0
wall = 2.0
floor_t = 2.0
cols, rows = 4, 3
hole_d = 4.0

ix = L - 2*wall          # interior width in X
iy = W - 2*wall          # interior width in Y
cw = (ix - (cols - 1)*wall) / cols   # cell size in X
ch = (iy - (rows - 1)*wall) / rows   # cell size in Y
part_h = H - floor_t

# Outer shell with 2 mm walls and 2 mm floor
tray = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
cavity = (cq.Workplane("XY", origin=(0, 0, floor_t))
          .box(ix, iy, part_h + 1.0, centered=(True, True, False)))
tray = tray.cut(cavity)

ov = 1.0  # overlap into walls/floor so unions are volumetric and robust

# Partitions running in Y (split into columns)
for i in range(1, cols):
    px = -ix/2 + i*(cw + wall) - wall/2
    p = (cq.Workplane("XY", origin=(px, 0, floor_t - ov))
         .box(wall, iy + 2*ov, part_h + ov, centered=(True, True, False)))
    tray = tray.union(p)

# Partitions running in X (split into rows)
for j in range(1, rows):
    py = -iy/2 + j*(ch + wall) - wall/2
    p = (cq.Workplane("XY", origin=(0, py, floor_t - ov))
         .box(ix + 2*ov, wall, part_h + ov, centered=(True, True, False)))
    tray = tray.union(p)

# One 4 mm drain hole in the floor of every cell
pts = []
for i in range(cols):
    for j in range(rows):
        pts.append((-ix/2 + i*(cw + wall) + cw/2,
                    -iy/2 + j*(ch + wall) + ch/2))

drill = (cq.Workplane("XY", origin=(0, 0, -ov))
         .pushPoints(pts).circle(hole_d/2).extrude(floor_t + 2*ov))
tray = tray.cut(drill)

result = tray