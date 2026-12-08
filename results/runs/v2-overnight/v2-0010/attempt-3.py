import cadquery as cq

# ---- Spring-free living-hinge bag clip (crisp packets) ----
# Overall: 75 mm long (X) x 30 mm wide (Y). Two 3 mm thick jaws.
# Closed jaw-face gap 1.5 mm; living hinge lets it open to 12 mm.
L, W = 75.0, 30.0
arm_t = 3.0                 # jaw plate thickness
gap = 1.5                   # closed gap between jaw faces
hinge_t = 0.8               # living hinge thickness
hinge_len = 20.0            # living hinge length across the width
tooth_h = 1.0               # interlocking tooth height
tooth_w = 1.2               # tooth width (leaves 0.3 mm side clearance)
pitch = 3.0                 # tooth pitch along Y
x_jaw0, x_jaw1 = 24.0, 72.0 # teeth span the jaw region
pad_l, pad_w, pad_h = 12.0, 8.0, 1.5   # thumb pads 8 mm wide
hole_d = 6.0                # lanyard hole

z_bot_top = arm_t                # 3.0  bottom jaw top face
z_top_bot = arm_t + gap          # 4.5  top jaw bottom face
z_top_top = z_top_bot + arm_t    # 7.5  top jaw top face

# ---- jaws ----
bottom = cq.Workplane("XY").box(L, W, arm_t, centered=(False, True, False))
top = (cq.Workplane("XY").box(L, W, arm_t, centered=(False, True, False))
       .translate((0, 0, z_top_bot)))

# ---- living hinge web at the folded end (x = 0), 0.8 thick, 20 long ----
hinge = (cq.Workplane("XY").box(hinge_t, hinge_len, z_top_top,
                                centered=(False, True, False)))

# ---- interlocking teeth across the jaw faces ----
teeth = []
yc = 3.0
while yc <= W - 3.0 + 1e-6:
    # tooth on bottom jaw (points up into the gap)
    teeth.append(cq.Workplane("XY")
                 .box(x_jaw1 - x_jaw0, tooth_w, tooth_h + 0.2, centered=(False, True, False))
                 .translate((x_jaw0, yc, z_bot_top - 0.2)))
    yc += pitch
yt = 1.5
while yt <= W - 1.5 + 1e-6:
    # tooth on top jaw, offset half a pitch so the combs interlock
    teeth.append(cq.Workplane("XY")
                 .box(x_jaw1 - x_jaw0, tooth_w, tooth_h + 0.2, centered=(False, True, False))
                 .translate((x_jaw0, yt, z_top_bot - tooth_h)))
    yt += pitch

# ---- thumb pads (8 mm wide) on the outer faces at the open end ----
pad_x0 = 60.0
bot_pad = (cq.Workplane("XY").box(pad_l, pad_w, pad_h, centered=(False, True, False))
           .translate((pad_x0, 0, -pad_h)))
top_pad = (cq.Workplane("XY").box(pad_l, pad_w, pad_h, centered=(False, True, False))
           .translate((pad_x0, 0, z_top_top)))
# grip ridges on the pads
ridges = []
for xr in (62.0, 65.5, 69.0):
    ridges.append(cq.Workplane("XY").box(1.2, pad_w - 2.0, 0.8,
                  centered=(False, True, False)).translate((xr, 0, -pad_h - 0.8)))
    ridges.append(cq.Workplane("XY").box(1.2, pad_w - 2.0, 0.8,
                  centered=(False, True, False)).translate((xr, 0, z_top_top + pad_h)))

# ---- assemble ----
result = bottom.union(top).union(hinge)
for t in teeth:
    result = result.union(t)
result = result.union(bot_pad).union(top_pad)
for r in ridges:
    result = result.union(r)

# ---- 6 mm lanyard hole near the folded end, through both jaws ----
hole = (cq.Workplane("XY").circle(hole_d / 2).extrude(z_top_top + 4)
        .translate((6.0, 0, -2.0)))
result = result.cut(hole)

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen)