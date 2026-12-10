import cadquery as cq

# ---------- parameters (mm) ----------
OD_R     = 59.0    # outer radius  -> 118 mm diameter
TOP_Z    = 8.0     # overall thickness
POCKET_R = 50.0    # mug seat diameter 100 mm
POCKET_Z = 5.0     # pocket floor height -> 3 mm retaining lip
CHAMFER  = 2.0     # chamfer on outer top edge

# ---------- revolved body profile ----------
profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(OD_R, 0)                      # underside
    .lineTo(OD_R, TOP_Z - CHAMFER)        # outer wall
    .lineTo(OD_R - CHAMFER, TOP_Z)        # top chamfer
    .lineTo(POCKET_R, TOP_Z)              # top rim
    .lineTo(POCKET_R, POCKET_Z)           # pocket wall
    .lineTo(0, POCKET_Z)                  # pocket floor
    .close()
)

body = profile.revolve(360, (0, 0, 0), (0, 0, 1))

# ---------- bottom relief: contact ring only, so it never rocks ----------
body = body.cut(cq.Workplane("XY").circle(40.0).extrude(1.0))

# ---------- radial vent grooves in the mug seat ----------
groove = (
    cq.Workplane("XY")
    .slot2D(38.0, 3.0)
    .extrude(2.0)
    .translate((26.0, 0.0, POCKET_Z - 1.0))
)
for i in range(12):
    body = body.cut(groove.rotate((0, 0, 0), (0, 0, 1), i * 30.0))

# ---------- soften edges ----------
body = body.edges(cq.selectors.NearestToPointSelector((POCKET_R, 0, POCKET_Z))).fillet(1.8)
body = body.edges(cq.selectors.NearestToPointSelector((OD_R, 0, 0))).fillet(1.0)

result = body