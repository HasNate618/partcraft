import cadquery as cq

# ---------- parameters (mm) ----------
W = 350.0                 # overall width
D = 90.0                  # overall depth (counter footprint)
H = [40.0, 80.0, 120.0]   # step heights (shelf top surfaces)
T = 4.0                   # shelf / side-wall / lip thickness
LIP = 15.0                # front lip height above each shelf
step_d = D / 3.0          # tread depth per step (90 / 3 = 30 mm)

# ---------- side walls: staircase silhouette in the Y-Z plane ----------
pts = [(0.0, 0.0)]
for i, h in enumerate(H):
    pts.append((i * step_d, h))
    pts.append(((i + 1) * step_d, h))
pts.append((D, 0.0))

wall = cq.Workplane("YZ").polyline(pts).close().extrude(T)   # x = 0..4
body = wall.union(wall.translate((W - T, 0, 0)))             # x = 346..350

# ---------- shelves (4 mm) and front lips (15 mm, full width) ----------
for i in range(3):
    y0 = i * step_d
    shelf = (cq.Workplane("XY")
             .box(W, step_d, T, centered=False)
             .translate((0, y0, H[i] - T)))
    lip = (cq.Workplane("XY")
           .box(W, T, LIP, centered=False)
           .translate((0, y0, H[i])))
    body = body.union(shelf).union(lip)

result = body.clean()