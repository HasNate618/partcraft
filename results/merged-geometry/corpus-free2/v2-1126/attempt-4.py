import cadquery as cq
import math

R = 25.0
H = 22.0
RT = 6.0
RB = 1.5
S45 = math.sqrt(0.5)

info = []
prof = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R - RB, 0)
    .threePointArc((R - RB + RB * S45, RB - RB * S45), (R, RB))
    .lineTo(R, H - RT)
    .threePointArc((R - RT + RT * S45, H - RT + RT * S45), (R - RT, H))
    .lineTo(0, H)
    .close()
)
info.append(("wire ok", prof.val().isValid()))
rev = prof.revolve(360.0, (0, 0, 0), (0, 0, 1))
rv = rev.val()
info.append(("revolve", rv.isValid(), rv.Volume(), len(rv.Solids()), rv.ShapeType()))

plain = cq.Workplane("XZ").moveTo(0, 0).lineTo(R, 0).lineTo(R, H).lineTo(0, H).close().revolve(360.0, (0, 0, 0), (0, 0, 1)).val()
info.append(("plain revolve", plain.isValid(), plain.Volume(), len(plain.Solids())))

raise ValueError(repr(info))