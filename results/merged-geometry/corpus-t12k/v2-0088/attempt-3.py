import cadquery as cq

# ---------------- backplate: 60 W x 4 thick x 90 tall, wall face at y = 0 ----------------
plate = cq.Workplane("XY").box(60, 4, 90, centered=(True, False, False))

# ---------------- hook: U-cradle profile in the YZ plane, 35 mm wide ----------------
# profile (y, z): arm slab 8 mm thick, rear wall 4 mm, front lip 4 mm
pts = [
    (0, 36),    # at the wall, underside
    (55, 36),   # out to full 55 mm projection
    (55, 56),   # front wall outer face
    (51, 56),   # front wall top
    (51, 44),   # inner floor, front
    (14, 44),   # inner floor, rear
    (14, 72),   # rear wall inner face
    (10, 72),   # rear wall top
    (10, 44),   # rear wall outer face down to the arm slab
    (0, 44),    # back along the slab top to the wall
]
hook = cq.Workplane("YZ").polyline(pts).close().extrude(17.5, both=True)

body = plate.union(hook)

# ---------------- two 4 mm mounting holes through the backplate ----------------
for z in (24, 66):
    body = body.cut(
        cq.Workplane("XZ").center(0, z).circle(2).extrude(10, both=True)
    )

# ---------------- 20 mm cable notch in the bottom edge (semicircular, 10 deep) ----------------
body = body.cut(cq.Workplane("XZ").circle(10).extrude(10, both=True))

# soften the two vertical junction lines where the hook side walls meet the backplate
sel = cq.selectors.BoxSelector((-18.0, 3.6, 35.5), (18.0, 4.4, 44.5))
try:
    body = body.edges(sel).fillet(2.0)
except Exception:
    pass

result = body