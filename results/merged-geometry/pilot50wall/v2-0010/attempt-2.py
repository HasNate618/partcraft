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

BAR_HALF_W = 5.0            # bars are 10 mm wide
BAR_YC = (-27.0, -9.0, 9.0, 27.0)   # 8 mm open channels between them
BAR_X0, BAR_X1 = -63.0, 52.0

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

# ---------------- soap deck: 4 flat-topped bars, open channels between ----------------
bars = (
    cq.Workplane("XY")
    .workplane(offset=2.5)                       # buried in the base so the union is solid
    .pushPoints([(0.0, yc) for yc in BAR_YC])
    .rect(BAR_X1 - BAR_X0, 2.0 * BAR_HALF_W)
    .extrude(BAR_TOP - 2.5)
    .translate(((BAR_X0 + BAR_X1) / 2.0, 0, 0))
)

# ---------------- drain slots at the low end ----------------
SLOT_YC = (-36.5, -18.0, 0.0, 18.0, 36.5)
SLOT_W = 4.5
drains = (
    cq.Workplane("XY")
    .workplane(offset=-2.0)
    .pushPoints([(0.0, yc) for yc in SLOT_YC])
    .rect(11.0, SLOT_W)                          # x: 52 .. 63
    .extrude(TOP_Z + 4.0)
    .translate((57.5, 0, 0))
)

result = body.cut(cavity).union(bars).cut(drains)