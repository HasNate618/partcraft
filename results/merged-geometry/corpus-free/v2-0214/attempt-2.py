import cadquery as cq

R      = 75.0     # outer radius (150 mm across)
H      = 24.0     # overall height
FLOOR  = 2.5      # floor thickness
WALL   = 2.5      # side wall thickness
RIB_H  = 8.0      # rib height above floor
RIB_W  = 3.0
RIB_R  = 63.0     # radial extent of the drainage grid

# ---------- saucer body: revolve a cross-section about Z ----------
profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(73, 0)
    .threePointArc((74.414, 0.586), (75, 2))
    .lineTo(75, 23.2)
    .threePointArc((74.766, 23.766), (74.2, 24))
    .lineTo(73.3, 24)
    .threePointArc((72.734, 23.766), (72.5, 23.2))
    .lineTo(72.5, 4.5)
    .threePointArc((71.914, 3.086), (70.5, 2.5))
    .lineTo(0, 2.5)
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