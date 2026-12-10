import cadquery as cq

# ---------------- dimensions (mm) ----------------
W      = 200.0   # stand width  (X)
D      = 200.0   # stand depth  (Y)
H0     = 8.0     # height at the front (low, laptop edge) end
H1     = 68.0    # height at the back  (high) end  -> ~16.7 deg tilt
LIP_T  = 7.0     # thickness of the front retaining lip
LIP_H  = 26.0    # height of the front retaining lip

# ---------------- wedge body ----------------
# profile in the YZ plane, extruded symmetrically along X
body = (
    cq.Workplane("YZ")
    .polyline([(0, 0), (D, 0), (D, H1), (0, H0)])
    .close()
    .extrude(W / 2, both=True)
)

# ---------------- front lip (stops the laptop sliding off) ----------------
lip = cq.Workplane("XY").box(W, LIP_T, LIP_H, centered=(True, False, False))
body = body.union(lip)

# ---------------- ventilation holes (vertical, straight through) ----------------
xs = [x for x in range(-80, 81, 20)]     # 9 columns
ys = [y for y in range(35, 186, 25)]     # 7 rows
pts = [(x, y) for y in ys for x in xs]
vents = cq.Workplane("XY").pushPoints(pts).circle(6.0).extrude(H1 + 2.0)
body = body.cut(vents)

# ---------------- soften the lip's top edges ----------------
body = body.edges(
    cq.selectors.BoxSelector((-W / 2 - 1, -1, LIP_H - 1), (W / 2 + 1, LIP_T + 1, LIP_H + 1))
).fillet(3.0)

result = body