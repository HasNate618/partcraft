import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
theta = 20.0        # board lean-back angle from vertical
W = 200.0           # board width  (fits A4 width)
t = 4.0             # board thickness
L = 258.0           # board length along the slope
fp = 6.0            # base plate thickness
ty, tz = -0.25, -5.0  # board placement offset in world Y / Z

# ---------------- tilted music board ----------------
board = (cq.Workplane("XY")
         .box(W, t, L + 10, centered=(True, False, False))
         .translate((0, 0, -10)))

# rear stiffening flanges along both side edges
for sx in (-1, 1):
    fl = (cq.Workplane("XY")
          .box(t, 10, L + 10, centered=(False, False, False))
          .translate((sx * W / 2 - (t if sx > 0 else 0), -10, -10)))
    board = board.union(fl)

# lean the board back, then drop it so it sinks into the base plate
board = board.rotate((0, 0, 0), (1, 0, 0), theta).translate((0, ty, tz))

# trim the bottom horizontally so it beds into the base plate
board = board.cut(cq.Workplane("XY").box(400, 400, 200).translate((0, -40, 3 - 100)))

# ---------------- base ----------------
# full-width front shelf (music rests here)
shelf = (cq.Workplane("XY")
         .box(W, 32, fp, centered=(True, False, False))
         .translate((0, -6, 0)))

# two rear feet arms
arm = (cq.Workplane("XY")
       .box(30, 99, fp, centered=(False, False, False))
       .translate((70, -105, 0)))
arm2 = arm.mirror("YZ")

# up-turned music ledge at the front of the shelf
lip = (cq.Workplane("XY")
       .box(W, 4, 18, centered=(True, False, False))
       .translate((0, 22, fp)))

# ---------------- side gussets (easel triangulation) ----------------
gpts = [(-2.0, 6.0), (-95.0, 6.0), (-95.0, 40.0), (-38.0, 100.0)]
gusset = cq.Workplane("YZ").polyline(gpts).close().extrude(t)
g_r = gusset.translate((W / 2 - t, 0, 0))
g_l = gusset.translate((-W / 2, 0, 0))

# ---------------- combine ----------------
result = (board.union(shelf).union(arm).union(arm2)
          .union(lip).union(g_r).union(g_l))