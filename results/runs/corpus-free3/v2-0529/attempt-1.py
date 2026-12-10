import cadquery as cq

# Cookbook stand: hollow wedge (A-frame) with front lip.
# X = depth (0 = back, 180 = front), Y = width, Z = up
W = 240.0
T = 8.0
DEPTH = 180.0

# outer side profile (X,Z)
outer_pts = [(0, 0), (DEPTH, 0), (DEPTH, 36), (164, 36), (164, 8), (46, 230), (0, 205.6)]
# inner cavity profile (walls 8 mm everywhere, open to the front above the lip)
cav_pts = [(8, 8), (154.9, 8), (42.6, 219.2), (8, 200.8)]

outer = cq.Workplane("XZ").polyline(outer_pts).close().extrude(W / 2, both=True)
cav = cq.Workplane("XZ").polyline(cav_pts).close().extrude((W - 2 * T) / 2, both=True)

result = outer.cut(cav)