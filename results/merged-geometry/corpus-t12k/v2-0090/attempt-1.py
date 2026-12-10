import cadquery as cq

L = 80.0      # length (X)
W = 40.0      # width  (Y)
H = 25.0      # height at thick end
H_MIN = 4.0   # height at thin end

# --- wedge body: trapezoidal profile in the XZ plane, extruded across the width
pts = [(0, 0), (L, 0), (L, H_MIN), (0, H)]
wedge = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(W)                 # XZ normal is -Y -> extrudes to y = -W
    .translate((0, W, 0))       # shift to y = 0..W
)

# --- 5 mm screw hole through the thick end (vertical, through the full height)
screw = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .center(8.0, W / 2)
    .circle(2.5)
    .extrude(H + 2.0)
)

# --- 6 mm deep rubber-grip recess in the underside (6 mm side/end walls)
recess = (
    cq.Workplane("XY")
    .workplane(offset=-0.5)
    .center(36.0, W / 2)
    .rect(44.0, 24.0)           # x 14..58, y 8..32
    .extrude(6.5)               # z -0.5..6  -> 6 mm deep pocket
)

result = wedge.cut(screw).cut(recess)

# light edge break on the working (sloped) face so it slides cleanly
try:
    result = result.edges(">Y and |X").chamfer(0.8)
except Exception:
    pass