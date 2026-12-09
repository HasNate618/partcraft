import cadquery as cq
import math

PITCH        = 1.814
THREAD_LEN   = 18.0
BORE_D       = 19.5
THREAD_DEPTH = 1.05
R_BORE = BORE_D / 2.0
R_RIB  = R_BORE - 0.05
W_BASE = 0.98 * PITCH
W_TOP  = W_BASE - 2.0 * math.tan(math.radians(30.0)) * THREAD_DEPTH

helix = cq.Wire.makeHelix(PITCH, THREAD_LEN, R_RIB)
prof = (cq.Workplane("XZ")
        .center(R_RIB, 0)
        .moveTo(0, -W_BASE / 2)
        .lineTo(0,  W_BASE / 2)
        .lineTo(THREAD_DEPTH,  W_TOP / 2)
        .lineTo(THREAD_DEPTH, -W_TOP / 2)
        .close())
thread = prof.sweep(helix, isFrenet=True)

# analytic expectation: profile area * helical path length
pa = (W_BASE + W_TOP) / 2.0 * THREAD_DEPTH
path_len = math.sqrt((math.pi * 2 * R_RIB) ** 2 + PITCH ** 2) * (THREAD_LEN / PITCH)
print("profile_area", pa, "path_len", path_len, "expected_vol", pa * path_len)

result = thread.val()