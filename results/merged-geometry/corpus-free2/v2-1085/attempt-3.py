import cadquery as cq
import math

P = 0.8
L_THREAD = 18.0
R_CREST = 2.49
Z_THREAD_START = 12.0

helix = cq.Wire.makeHelix(pitch=P, height=L_THREAD, radius=2.2)
prof = (
    cq.Workplane("XZ")
    .polyline([(1.90, -0.30), (R_CREST, -0.05), (R_CREST, 0.05), (1.90, 0.30)])
    .close()
)
thread = prof.sweep(helix, makeSolid=True, isFrenet=True).translate((0, 0, Z_THREAD_START)).val()
print("thread valid", thread.isValid(), "solids", len(thread.Solids()), "vol", thread.Volume())
result = thread