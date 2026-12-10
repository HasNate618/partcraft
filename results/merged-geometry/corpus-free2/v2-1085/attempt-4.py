import cadquery as cq
import math

P = 0.8
L_THREAD = 18.0
R_MINOR = 2.07
R_CREST = 2.49
HEAD_R = 7.0
HEAD_H = 10.0
Z_THREAD_START = 12.0
TIP_Z = 30.0

body = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(HEAD_R, 0)
    .lineTo(HEAD_R, HEAD_H - 0.7)
    .lineTo(HEAD_R - 0.7, HEAD_H)
    .lineTo(4.5, HEAD_H)
    .threePointArc((3.08579, 10.58579), (2.5, 12.0))
    .lineTo(2.5, TIP_Z)
    .lineTo(0, TIP_Z)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
).val()
print("body valid", body.isValid(), "vol", body.Volume(), "solids", len(body.Solids()))

tube = (
    cq.Workplane("XY").workplane(offset=Z_THREAD_START).circle(3.2).circle(R_MINOR).extrude(30.0)
).val()
part = body.cut(tube)
print("after tube cut: valid", part.isValid(), "vol", part.Volume(), "solids", len(part.Solids()))

helix = cq.Wire.makeHelix(pitch=P, height=L_THREAD, radius=2.2)
prof = (
    cq.Workplane("XZ")
    .polyline([(1.90, -0.30), (R_CREST, -0.05), (R_CREST, 0.05), (1.90, 0.30)])
    .close()
)
thread = prof.sweep(helix, makeSolid=True, isFrenet=True).translate((0, 0, Z_THREAD_START)).val()
part2 = part.fuse(thread)
print("after fuse: valid", part2.isValid(), "vol", part2.Volume(), "solids", len(part2.Solids()))
result = part2