import cadquery as cq

# ---- dimensions (mm)
base_d, base_t = 50.0, 5.0     # flat base disc
post_d, post_h = 30.0, 60.0    # central post
flange_d, flange_t = 70.0, 4.0 # top flange
slot_w = 25.0                  # cable slot width
slot_back = 6.0                # slot back wall distance from axis (-Y side)
notch_w, notch_depth = 6.0, 6.0

z_post_top = base_t + post_h
z_top = z_post_top + flange_t

# ---- base disc
base = cq.Workplane("XY").circle(base_d / 2).extrude(base_t)

# ---- central post (with a 2 mm stress-relief gusset at its foot)
gusset = (cq.Workplane("XY").workplane(offset=base_t).circle(post_d / 2 + 3.0)
          .workplane(offset=2.0).circle(post_d / 2).loft())
post = (gusset.union(cq.Workplane("XY").workplane(offset=base_t)
                     .circle(post_d / 2).extrude(post_h)))

# ---- 25 mm wide slot down the post, open on the +Y side, past the axis
slot_y0 = -slot_back
slot_y1 = post_d / 2 + 1.0
slot = (cq.Workplane("XY")
        .center(0, (slot_y0 + slot_y1) / 2)
        .rect(slot_w, slot_y1 - slot_y0)
        .extrude(z_top + 5))
post = post.cut(slot)

# ---- top flange
flange = (cq.Workplane("XY").workplane(offset=z_post_top)
          .circle(flange_d / 2).extrude(flange_t))

body = base.union(post).union(flange)

# ---- two 6 mm cable grip notches on the flange edge (180 deg apart, on X axis)
r_in = flange_d / 2 - notch_depth
for sx in (1, -1):
    n = (cq.Workplane("XY").workplane(offset=z_post_top - 1)
         .center(sx * ((r_in + flange_d / 2 + 1) / 2), 0)
         .rect((flange_d / 2 + 1 - r_in), notch_w)
         .extrude(flange_t + 2))
    body = body.cut(n)

result = body