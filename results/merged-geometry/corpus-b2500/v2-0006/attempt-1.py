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

# soften the two vertical corners of the tall back end
try:
    vert = wedge.edges("|Z").edges(
        cq.selectors.BoxSelector((-0.5, -W, -1.0), (0.5, W, H + 1.0))
    )
    if len(vert.vals()) == 2:
        wedge = vert.fillet(4.0)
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

result = wedge