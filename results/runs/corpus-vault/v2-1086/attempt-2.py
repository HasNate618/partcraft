import cadquery as cq
from math import tan, radians, pi

PITCH      = 1.5
THREAD_LEN = 18.0
R_APEX     = 10.0
R_CREST    = 9.85
R_ROOT     = 9.05
R_CORE     = 9.10
R_BURY     = 8.60
FLANK      = tan(radians(30.0))
HEAD_H     = 12.0

half_crest = (R_APEX - R_CREST) * FLANK
half_root  = (R_APEX - R_ROOT) * FLANK

profile = cq.Workplane("XZ").polyline([
    (R_BURY,  -half_root),
    (R_ROOT,  -half_root),
    (R_CREST, -half_crest),
    (R_CREST,  half_crest),
    (R_ROOT,   half_root),
    (R_BURY,   half_root),
]).close()

helix  = cq.Wire.makeHelix(pitch=PITCH, height=THREAD_LEN + PITCH/2.0, radius=R_CORE)
thread = profile.sweep(helix, isFrenet=True)

print("profile bbox:", profile.val().BoundingBox())
print("helix bbox:", helix.BoundingBox())
print("thread bbox:", thread.val().BoundingBox())
print("thread solids:", len(thread.solids().vals()))

result = thread