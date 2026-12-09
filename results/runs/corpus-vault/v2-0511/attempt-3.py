import cadquery as cq

# ---------------- dimensions (mm) ----------------
W       = 200.0   # overall width  (X) - fits a 220 x 220 print bed
D       = 180.0   # overall depth  (Y)
H       = 115.0   # overall height (Z) to top of platform
T       = 10.0    # wall / plate thickness
TOP_T   = 12.0    # top platform thickness
SHELF_Z = 52.0    # shelf underside height
SHELF_T = 10.0    # shelf thickness
R       = 8.0     # outer vertical corner radius
LIP_W   = 180.0   # front lip width
LIP_D   = 9.0     # front lip depth
LIP_H   = 7.0     # front lip height

CAV_H   = H - TOP_T          # 103 - open tunnel height under the platform
IN_W    = W - 2.0 * T        # 180 - interior width

# 1. outer shell block with rounded vertical corners
body = (cq.Workplane("XY")
        .box(W, D, H, centered=(True, True, False))
        .edges("|Z").fillet(R))

# 2. hollow the front-to-back tunnel that leaves the two side walls + top platform
body = body.cut(cq.Workplane("XY")
                .box(IN_W, D + 2.0, CAV_H, centered=(True, True, False)))

# 3. shelf (overlaps walls slightly - trimmed by the window cut later)
shelf = (cq.Workplane("XY", origin=(0, 0, SHELF_Z))
         .box(IN_W + 2.0, D, SHELF_T, centered=(True, True, False)))
body = body.union(shelf)

# 4. centre divider - supports platform + shelf, keeps bridges short
divider = (cq.Workplane("XY")
           .box(T, D, CAV_H, centered=(True, True, False)))
body = body.union(divider)

# 5. decorative / cable-routing windows in both side walls
win_pts = [(-52, 20), (52, 20), (52, 50), (28, 74), (-28, 74), (-52, 50)]
for x0, depth in ((90.0, 15.0), (-105.0, 15.0)):
    body = body.cut(cq.Workplane("YZ", origin=(x0, 0, 0))
                    .polyline(win_pts).close()
                    .extrude(depth))
body = body.clean()

# 6. cable pass-through slot at the back of the platform
body = body.cut(cq.Workplane("XY", origin=(0, 75.0, CAV_H - 1.0))
                .slot2D(24.0, 26.0, 90.0)
                .extrude(TOP_T + 4.0))

# 7. front lip so the monitor base cannot slide off
body = body.union(cq.Workplane("XY", origin=(0, -D / 2.0 + LIP_D / 2.0, H - 1.0))
                  .box(LIP_W, LIP_D, LIP_H + 1.0, centered=(True, True, False)))

result = body