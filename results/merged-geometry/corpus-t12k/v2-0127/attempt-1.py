import cadquery as cq
from math import cos, sin, radians

# ---------------- dimensions (mm) ----------------
base_r      = 38.0   # base disc radius
base_h      = 5.0    # base thickness
rim_fillet  = 2.0
bot_chamfer = 1.0

n_posts     = 6
ring_r      = 24.0   # radius of the post pitch circle
post_d      = 6.0    # post stem diameter
post_h      = 38.0   # post stem height above the base
flare_r     = 4.6    # gusset radius where post meets base
flare_h     = 1.6
cap_d       = 11.0   # mushroom cap diameter (keeps bobbles on)
cap_h       = 6.0
cap_fillet  = 1.0

# ---------------- base disc ----------------
base = (
    cq.Workplane("XY")
    .circle(base_r)
    .extrude(base_h)
    .faces("<Z").edges().chamfer(bot_chamfer)   # elephant-foot relief
    .faces(">Z").edges().fillet(rim_fillet)     # soft outer rim
)

# ---------------- one mushroom post ----------------
post = (
    cq.Workplane("XY")
    .circle(flare_r)                            # z = 0        : gusset foot
    .workplane(offset=flare_h)
    .circle(post_d / 2.0)                       # z = 1.6      : stem
    .workplane(offset=post_h - flare_h)
    .circle(post_d / 2.0)                       # z = 38       : stem top
    .workplane(offset=cap_h)
    .circle(cap_d / 2.0)                        # z = 44       : cap top
    .loft(ruled=True)
    .faces(">Z").edges().fillet(cap_fillet)     # rounded cap edge
)

# ---------------- assemble ----------------
holder = base
for i in range(n_posts):
    a = radians(360.0 / n_posts * i)
    holder = holder.union(
        post.translate((ring_r * cos(a), ring_r * sin(a), base_h))
    )

result = holder