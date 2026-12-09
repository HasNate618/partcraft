import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
SHANK_LEN = 25.0      # M6 threaded shank length
PITCH     = 1.0       # M6 coarse pitch
R_CREST   = 3.0       # major radius (thread crest)
R_CORE    = 2.5       # core / minor radius
HEAD_R    = 9.0       # knurled head radius (D18)
HEAD_H    = 12.0      # head height
FIL_R     = 4.0       # fillet at head-shank junction
PAD_L     = 30.0      # paddle width  (X)
PAD_W     = 18.0      # paddle depth  (Y)
PAD_T     = 8.0       # paddle thickness  (45 - 25 - 12)
N_KNURL   = 24        # knurl grooves

# print orientation: paddle flat on the bed, shank pointing straight up
Z_HEAD_B = PAD_T                    # 8   head bottom
Z_HEAD_T = Z_HEAD_B + HEAD_H        # 20  head top
Z_TIP    = Z_HEAD_T + SHANK_LEN     # 45  shank tip

# ---------------- paddle (30 x 18 stadium, 8 thick, bevelled edges) ----------------
CH = 1.5   # paddle edge bevel

def stadium(w, l, z):
    """Closed stadium (slot) wire of width w and overall length l, in plane Z=z."""
    h = (l - w) / 2.0
    return (
        cq.Workplane("XY", origin=(0, 0, z))
        .moveTo(-h, w / 2)
        .lineTo(h, w / 2)
        .threePointArc((l / 2, 0), (h, -w / 2))
        .lineTo(-h, -w / 2)
        .threePointArc((-l / 2, 0), (-h, w / 2))
        .close()
        .wire()
        .val()
    )

pad = (
    cq.Workplane("XY")
    .add(stadium(PAD_W - 2 * CH, PAD_L - 2 * CH, 0.0))
    .add(stadium(PAD_W, PAD_L, CH))
    .add(stadium(PAD_W, PAD_L, PAD_T - CH))
    .add(stadium(PAD_W - 2 * CH, PAD_L - 2 * CH, PAD_T))
    .loft(ruled=True)
)

# ---------------- knurled head (straight knurl, 24 flutes) ----------------
def knurl_pts(n, r_tip, r_root, flat_frac=0.35):
    step = 2.0 * math.pi / n
    hf = step * flat_frac / 2.0
    pts = []
    for i in range(n):
        a = i * step
        pts.append((r_tip * math.cos(a - hf), r_tip * math.sin(a - hf)))
        pts.append((r_tip * math.cos(a + hf), r_tip * math.sin(a + hf)))
        am = a + step / 2.0
        pts.append((r_root * math.cos(am), r_root * math.sin(am)))
    return pts

head = (
    cq.Workplane("XY")
    .polyline(knurl_pts(N_KNURL, HEAD_R, HEAD_R - 0.6))
    .close()
    .extrude(HEAD_H)
    .translate((0, 0, Z_HEAD_B))
)

# ---------------- shank + 4 mm fillet (revolved profile) ----------------
r_out = R_CORE + FIL_R          # 6.5
diag  = FIL_R / math.sqrt(2.0)  # 2.828
core = (
    cq.Workplane("XZ")
    .moveTo(0, Z_HEAD_T)
    .lineTo(r_out, Z_HEAD_T)
    .threePointArc((r_out - diag, Z_HEAD_T + FIL_R - diag), (R_CORE, Z_HEAD_T + FIL_R))
    .lineTo(R_CORE, Z_TIP)
    .lineTo(0, Z_TIP)
    .close()
    .revolve(360, (0, 0), (0, 1))
)

# ---------------- M6 x 1.0 thread ----------------
helix = cq.Wire.makeHelix(pitch=PITCH, height=SHANK_LEN, radius=2.72)
prof = (
    cq.Workplane("XZ")
    .moveTo(R_CORE - 0.05, -0.23)
    .lineTo(R_CREST, -0.0625)
    .lineTo(R_CREST, 0.0625)
    .lineTo(R_CORE - 0.05, 0.23)
    .close()
)
thread = prof.sweep(helix, isFrenet=True).translate((0, 0, Z_HEAD_T))

# ---------------- assembly ----------------
result = pad.union(head).union(core).union(thread).clean()