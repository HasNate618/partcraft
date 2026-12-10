import cadquery as cq

# ---------------- parameters (mm) ----------------
BW, BD = 100.0, 72.0      # body footprint (X, Y)
BR = 14.0                 # corner radius
BH = 54.0                 # body straight-wall height (neck step starts here)
NECK_H = 8.0              # neck height
T = 2.8                   # wall thickness
FLOOR = 3.0               # floor thickness
GAP = 0.4                 # print-in-place clearance
LID_T = 4.0               # lid plate thickness
TAB = 8.0                 # finger-tab reach at the front
STRAP_T = 1.0             # exposed living-hinge strap thickness
BITE = 0.2                # strap penetration into body / lid (guarantees fuse)
STRAP_W = 46.0            # living-hinge strap width
STRAP_BOT = 52.0          # strap bottom

RIM = BH + NECK_H          # 62.0 body top face
LID_BOT = RIM + GAP        # 62.4 lid underside
LID_TOP = LID_BOT + LID_T  # 66.4 lid top
SKIRT_BOT = LID_BOT - 7.0  # 55.4 skirt lower edge

neck_w, neck_d = BW - 2 * T, BD - 2 * T
neck_r = BR - T
skirt_in_w, skirt_in_d = neck_w + 2 * GAP, neck_d + 2 * GAP
skirt_in_r = neck_r + GAP
open_w, open_d = neck_w - 2 * T, neck_d - 2 * T   # 88.8 x 60.8 mouth
YB = -BD / 2.0                                     # -36.0 back face


def rbox(w, d, h, r, z0):
    """rounded-rectangle prism, centred on XY, from z0 up by h"""
    s = cq.Workplane("XY").workplane(offset=z0).rect(w, d).extrude(h)
    if r > 0:
        s = s.edges("|Z").fillet(r)
    return s


# ---------------- body ----------------
body = rbox(BW, BD, BH, BR, 0.0).union(rbox(neck_w, neck_d, NECK_H, neck_r, BH))
body = body.cut(rbox(BW - 2 * T, BD - 2 * T, BH - FLOOR + 1, BR - T, FLOOR))
body = body.cut(rbox(open_w, open_d, NECK_H + 1, neck_r - T, BH))

# ---------------- lid ----------------
lid = rbox(BW, BD, LID_T, BR, LID_BOT)                       # top plate
lid = lid.union(rbox(56.0, 16.0, LID_T, 6.0, LID_BOT).translate((0, BD / 2 - 4.0, 0)))  # finger tab

skirt = rbox(BW, BD, LID_BOT - SKIRT_BOT, BR, SKIRT_BOT).cut(
    rbox(skirt_in_w, skirt_in_d, LID_BOT - SKIRT_BOT + 2, skirt_in_r, SKIRT_BOT - 1)
)
lid = lid.union(skirt)
# open the skirt across the hinge bay so the strap is free to flex
lid = lid.cut(
    cq.Workplane("XY").workplane(offset=SKIRT_BOT - 0.5)
    .center(0, YB - 1.0).rect(STRAP_W, 5.0)
    .extrude((LID_BOT + 0.01) - (SKIRT_BOT - 0.5))
)

# ---------------- living-hinge strap: the only joint between body and lid ----------------
strap = (
    cq.Workplane("XY").workplane(offset=STRAP_BOT)
    .center(0, YB - STRAP_T / 2.0 + BITE / 2.0).rect(STRAP_W, STRAP_T + BITE)
    .extrude(LID_TOP - STRAP_BOT)
)

result = body.union(strap).union(lid)

# ---------------- bone engraving on the lid top ----------------
bone = cq.Workplane("XY").workplane(offset=LID_TOP - 0.6).rect(40.0, 13.0).extrude(1.2)
for sx in (-1, 1):
    for sy in (-1, 1):
        bone = bone.union(
            cq.Workplane("XY").workplane(offset=LID_TOP - 0.6)
            .center(sx * 20.0, sy * 6.5).circle(8.5).extrude(1.2)
        )
result = result.cut(bone)

n = len(result.solids().vals())
if n != 1:
    raise ValueError("solid count = %d" % n)
result = result.clean()