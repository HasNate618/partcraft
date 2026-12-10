import cadquery as cq

L, W, H = 100.0, 45.0, 30.0   # length, back width, back height
NW, NH = 8.0, 2.0             # nose width, nose height

# --- wedge body: loft from the tall back face to the thin nose face ---
wedge = (
    cq.Workplane("YZ")
    .center(0, H / 2)
    .rect(W, H)
    .workplane(offset=L)
    .center(0, NH / 2)
    .rect(NW, NH)
    .loft()
)

# soften the two long top-side edges (leaves the 45 mm base and 30 mm height intact)
try:
    side_edges = wedge.edges(
        cq.selectors.BoxSelector((10.0, -30.0, 1.0), (90.0, 30.0, 31.0))
    )
    if len(side_edges.vals()) == 2:
        wedge = side_edges.fillet(3.0)
except Exception:
    pass

# 20 mm wide rubber-grip recess in the underside (4 mm deep capsule pocket)
grip = (
    cq.Workplane("XY")
    .center(20.0, 0)
    .slot2D(30.0, 20.0)
    .extrude(4.0)
)
wedge = wedge.cut(grip)

# 6 mm lanyard hole through the back end
lanyard = (
    cq.Workplane("XZ")
    .center(12.0, 19.0)
    .circle(3.0)
    .extrude(40.0, both=True)
)
wedge = wedge.cut(lanyard)

result = wedge.intersect(
    cq.Workplane("XY").box(300.0, 300.0, 3.0, centered=(True, True, False))
)