import cadquery as cq
import math

R = 25.0
H = 22.0
RT = 6.0
RB = 1.5
BORE_D = 10.6
NUT_AF = 17.2
NUT_AC = NUT_AF / math.cos(math.radians(30.0))
POCKET_DEPTH = 11.0
S45 = math.sqrt(0.5)

profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R - RB, 0)
    .threePointArc((R - RB + RB * S45, RB - RB * S45), (R, RB))
    .lineTo(R, H - RT)
    .threePointArc((R - RT + RT * S45, H - RT + RT * S45), (R - RT, H))
    .lineTo(0, H)
    .close()
)
body = profile.revolve(360.0, (0, 0, 0), (0, 0, 1))

bore = cq.Solid.makeCylinder(BORE_D / 2.0, 3.0 * H, (0, 0, H), (0, 0, -1))
pocket = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .polygon(6, NUT_AC)
    .extrude(POCKET_DEPTH + 1.0)
)
body = body.cut(bore).cut(pocket)

solid = body.val()
print("valid:", solid.isValid(), "vol:", solid.Volume(), "solids:", len(solid.Solids()))
result = cq.Workplane().add(solid)