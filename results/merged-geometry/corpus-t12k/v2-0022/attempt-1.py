import cadquery as cq

PLATE_W, PLATE_H, PLATE_T = 60.0, 80.0, 4.0
CORNER_R = 8.0
HOOK_W = 26.0

# ---------------- wall plate (adhesive side at Y=0) ----------------
plate = (
    cq.Workplane("XY")
    .box(PLATE_W, PLATE_T, PLATE_H)
    .translate((0.0, PLATE_T / 2.0, PLATE_H / 2.0))
    .edges("|Y")
    .fillet(CORNER_R)
)

# ---------------- hook profile in the YZ plane ----------------
# local Y = outward from wall, local Z = up
A = (-2.0, 13.0)   # underside ramp start (buried in the plate)
B = (26.0, 41.0)   # end of the 45 deg self-supporting support ramp
D = (30.5, 52.0)   # outer bulge of the tip
E = (28.0, 58.0)   # tip top
F = (18.0, 44.0)   # valley floor (where a coat rests)
G = (-2.0, 52.0)   # valley top against the plate

hook = (
    cq.Workplane("YZ")
    .moveTo(*A)
    .lineTo(*B)
    .threePointArc((30.0, 46.5), D)
    .threePointArc((30.3, 55.2), E)
    .threePointArc((23.2, 53.0), F)
    .threePointArc((9.0, 47.0), G)
    .close()
    .extrude(HOOK_W)
    .translate((-HOOK_W / 2.0, PLATE_T, 0.0))
)
hook = hook.edges().fillet(2.0)

body = plate.union(hook)

# ---------------- shallow adhesive-pad recess in the back face ----------------
recess = (
    cq.Workplane("XY")
    .box(PLATE_W - 10.0, 1.0, PLATE_H - 10.0)
    .translate((0.0, 0.0, PLATE_H / 2.0))
    .edges("|Y")
    .fillet(6.0)
)

result = body.cut(recess)