import cadquery as cq

R      = 75.0     # outer radius (150 mm across)
H      = 24.0     # overall height
FLOOR  = 3.0      # floor thickness
WALL   = 3.0      # side wall thickness
RIB_H  = 8.0      # rib height above floor
RIB_W  = 3.0
RIB_R  = 63.0     # radial extent of the drainage grid

# ---------- saucer body: revolve a cross-section about Z ----------
profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(73, 0)
    .threePointArc((74.414, 0.586), (75, 2))
    .lineTo(75, 23)
    .threePointArc((74.707, 23.707), (74, 24))
    .lineTo(73, 24)
    .threePointArc((72.293, 23.707), (72, 23))
    .lineTo(72, 5)
    .threePointArc((71.414, 3.586), (70, 3))
    .lineTo(0, 3)
    .close()
)
body = profile.revolve(360, (0, 0, 0), (0, 1, 0))

# ---------- raised drainage grid inside ----------
ribs = None
for rr in (22.0, 42.0, 62.0):
    ring = (
        cq.Workplane("XY")
        .workplane(offset=FLOOR - 1.0)
        .circle(rr + RIB_W / 2.0)
        .circle(rr - RIB_W / 2.0)
        .extrude(RIB_H + 1.0)
    )
    ribs = ring if ribs is None else ribs.union(ring)

for ang in (0.0, 45.0, 90.0, 135.0):
    bar = (
        cq.Workplane("XY")
        .workplane(offset=FLOOR - 1.0)
        .box(2 * RIB_R, RIB_W, RIB_H + 1.0, centered=(True, True, False))
        .rotate((0, 0, 0), (0, 0, 1), ang)
    )
    ribs = ribs.union(bar)

result = body.union(ribs)