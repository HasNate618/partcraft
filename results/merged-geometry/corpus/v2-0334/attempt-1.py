import cadquery as cq

# ---------------- parameters (mm) ----------------
BW, BD = 100.0, 72.0      # body footprint (X, Y)
BR = 14.0                 # corner radius
BH = 54.0                 # body straight-wall height (step / neck starts here)
NECK_H = 8.0              # neck height
T = 2.8                   # wall thickness
FLOOR = 3.0               # floor thickness
GAP = 0.4                 # print-in-place clearance
LID_T = 4.0               # lid plate thickness
TAB = 8.0                 # finger-tab reach at the front
STRAP_T = 1.0             # living-hinge strap thickness
STRAP_W = 46.0            # living-hinge strap width
STRAP_BOT = 52.0          # strap bottom (fused to body wall here)

RIM = BH + NECK_H         # 62.0  body top face
LID_BOT = RIM + GAP       # 62.4  lid underside
LID_TOP = LID_BOT + LID_T # 66.4  lid top
SKIRT_BOT = LID_BOT - 7.0 # 55.4  skirt lower edge

neck_w, neck_d = BW - 2 * T, BD - 2 * T      # 94.4 x 66.4
neck_r = BR - T                              # 11.2
skirt_in_w, skirt_in_d = neck_w + 2 * GAP, neck_d + 2 * GAP
skirt_in_r = neck_r + GAP
open_w, open_d = neck_w - 2 * T, neck_d - 2 * T   # 88.8 x 60.8 mouth


def rrect(w, d, r):
    return cq.Workplane("XY").rect(w, d).vertices().fillet(r)


# ---------------- body ----------------
body = (
    rrect(BW, BD, BR).extrude(BH)
    .union(cq.Workplane("XY").workplane(offset=BH).rect(neck_w, neck_d)
           .vertices().fillet(neck_r).extrude(NECK_H))
)
# inner cavity: wider below the step, mouth section above
body = body.cut(
    cq.Workplane("XY").workplane(offset=FLOOR).rect(BW - 2 * T, BD - 2 * T)
    .vertices().fillet(BR - T).extrude(BH - FLOOR + 1)
).cut(
    cq.Workplane("XY").workplane(offset=BH).rect(open_w, open_d)
    .vertices().fillet(neck_r - T).extrude(NECK_H + 1)
)

# ---------------- lid ----------------
lid = cq.Workplane("XY").workplane(offset=LID_BOT).rect(BW, BD).vertices().fillet(BR).extrude(LID_T)
# finger tab at the front
lid = lid.union(
    cq.Workplane("XY").workplane(offset=LID_BOT).center(0, BD / 2).rect(2 * 28, 2 * (TAB / 2 + 4))
    .vertices().fillet(6).extrude(LID_T)
)
# skirt (drops over the neck, flush with the body outside)
skirt = (
    cq.Workplane("XY").workplane(offset=SKIRT_BOT).rect(BW, BD).vertices().fillet(BR)
    .extrude(LID_BOT - SKIRT_BOT)
    .cut(cq.Workplane("XY").workplane(offset=SKIRT_BOT - 1).rect(skirt_in_w, skirt_in_d)
         .vertices().fillet(skirt_in_r).extrude(LID_BOT - SKIRT_BOT + 2))
)
lid = lid.union(skirt)
# clear the skirt across the hinge bay so the strap is free to flex
lid = lid.cut(
    cq.Workplane("XY").workplane(offset=SKIRT_BOT - 0.5).center(0, -BD / 2 - 1.0)
    .rect(STRAP_W, 5.0).extrude(LID_BOT - SKIRT_BOT + 1)
)

# ---------------- living-hinge strap ----------------
strap = (
    cq.Workplane("XY").workplane(offset=STRAP_BOT)
    .center(0, -BD / 2 - STRAP_T / 2).rect(STRAP_W, STRAP_T)
    .extrude(LID_TOP - STRAP_BOT)
)

result = body.union(lid).union(strap)

# ---------------- bone engraving on the lid ----------------
bone = cq.Workplane("XY").workplane(offset=LID_TOP - 0.6).rect(40.0, 13.0).extrude(1.2)
for sx in (-1, 1):
    for sy in (-1, 1):
        bone = bone.union(
            cq.Workplane("XY").workplane(offset=LID_TOP - 0.6)
            .center(sx * 20.0, sy * 6.5).circle(8.5).extrude(1.2)
        )
result = result.cut(bone)

result = result.clean()