import cadquery as cq
from math import tan, radians

PITCH   = 25.4 / 16.0
R_BORE  = 4.00
R_ROOT  = 4.90
BOSS_H  = 12.0

half_base = (R_ROOT - R_BORE) * tan(radians(30.0))
z0 = -0.7
prof = (cq.Workplane("XZ")
        .moveTo(R_BORE, z0 - half_base)
        .lineTo(R_ROOT, z0 - 0.05)
        .lineTo(R_ROOT, z0 + 0.05)
        .lineTo(R_BORE, z0 + half_base)
        .close())
helix = cq.Wire.makeHelix(pitch=PITCH, height=BOSS_H + 1.4, radius=R_ROOT).translate((0, 0, z0))
groove = prof.sweep(cq.Workplane(obj=helix), isFrenet=True)
print("groove type:", groove.val().ShapeType())
result = groove