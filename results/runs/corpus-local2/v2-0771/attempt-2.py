import cadquery as cq

W, H, D = 250.0, 70.0, 50.0
t = 3.0
floor_t = 3.0
lip_h = 15.0
shelf_d = 45.0

# --- back plate (lies on the print bed) -------------------------------------
back = cq.Workplane("XY").box(W, H, t, centered=False)

# --- shelf floor, standing out from the back plate --------------------------
floor_len = D - t - t            # 44 mm of floor, lip adds the last 3 mm
floor = (
    cq.Workplane("XY")
    .box(W, floor_t, floor_len, centered=False)
    .translate((0, 0, t))
)

# --- front lip (15 mm above the floor top) ----------------------------------
lip = (
    cq.Workplane("XY")
    .box(W, lip_h, t, centered=False)
    .translate((0, floor_t, t + floor_len))
)

# --- side walls, tapered from full height at the back to lip height at front
profile_pts = [(0.0, t), (H, t), (floor_t + lip_h, shelf_d), (0.0, shelf_d)]
side_r = (
    cq.Workplane("YZ")
    .polyline(profile_pts)
    .close()
    .extrude(t)
)
side_l = side_r.translate((W - t, 0, 0))

rack = back.union(floor).union(lip).union(side_r).union(side_l)

# --- two keyhole slots in the back plate ------------------------------------
def keyhole(xk, yk):
    thru = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(xk, yk)
        .circle(4.5)
        .extrude(6.0)
    )
    slot = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(xk, yk + 7.0 + 2.5)
        .rect(5.0, 14.0)
        .extrude(6.0)
    )
    pocket_c = (
        cq.Workplane("XY")
        .workplane(offset=-0.5)
        .center(xk, yk)
        .circle(5.5)
        .extrude(1.7)
    )
    pocket_s = (
        cq.Workplane("XY")
        .workplane(offset=-0.5)
        .center(xk, yk + 7.0 + 3.5)
        .rect(7.0, 15.0)
        .extrude(1.7)
    )
    return thru.union(slot).union(pocket_c).union(pocket_s)

for xk in (55.0, 195.0):
    rack = rack.cut(keyhole(xk, 34.0))

result = rack