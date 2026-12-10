import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W = 132.0, 92.0          # overall footprint
H = 20.0                    # wall height
WALL = 4.5                  # wall thickness
R_OUT, R_IN = 10.0, 5.0     # outer / inner corner radii

IX = L / 2.0 - WALL         # 61.5 interior half-length
IY = W / 2.0 - WALL         # 41.5 interior half-width

FLOOR_LOW = 4.0             # interior floor at +X (drain end)
FLOOR_HIGH = 8.5            # interior floor at -X (high end)
BAR_TOP = 13.0              # flat top of the soap deck bars
TOP_Z = H                   # rim height

# ---------------- outer shell ----------------
body = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z")
    .fillet(R_OUT)
)

# ---------------- interior cavity: floor slopes down toward +X ----------------
cavity = (
    cq.Workplane("XZ")
    .polyline([
        (-IX, FLOOR_HIGH),
        (IX, FLOOR_LOW),
        (IX, TOP_Z + 6.0),
        (-IX, TOP_Z + 6.0),
    ])
    .close()
    .extrude(W)                 # extrudes along -Y, then re-centre
    .translate((0, W / 2.0, 0))
    .edges("|Z")
    .fillet(R_IN)
)

# ---------------- soap deck: 4 flat-topped bars, channels between them ----------------
bars = (
    cq.Workplane("XY")
    .workplane(offset=3.0)                       # sunk 1 mm into the base so the union is solid
    .pushPoints([(0.0, yc) for yc in (-27.0, -9.0, 9.0, 27.0)])
    .rect(115.0, 10.0)                           # x: -63 .. +52
    .extrude(BAR_TOP - 3.0)
    .translate((-5.5, 0, 0))
)

# ---------------- drain slots at the low end ----------------
drains = (
    cq.Workplane("XY")
    .workplane(offset=-2.0)
    .pushPoints([(0.0, yc) for yc in (-36.0, -18.0, 0.0, 18.0, 36.0)])
    .rect(10.0, 7.0)                             # x: 52 .. 62
    .extrude(TOP_Z + 4.0)
    .translate((57.0, 0, 0))
)

result = body.cut(cavity).union(bars).cut(drains)