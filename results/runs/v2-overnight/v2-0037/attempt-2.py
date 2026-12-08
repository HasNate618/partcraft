import cadquery as cq

# Adhesive desk cable clip — holds a ~4 mm phone-charger cable.
# Base 24 x 14 x 3 mm with a 20 x 10 x 1 mm recess in the bottom for an
# adhesive tape pad; C-clip bore 5.2 mm, snap slot 3.6 mm with retention
# lips narrowing the mouth to 2.6 mm so the cable clicks in and stays.

base_l, base_w, base_t = 24.0, 14.0, 3.0
pad_l, pad_w, pad_d = 20.0, 10.0, 1.0   # adhesive pad recess (bottom face)
bore_r = 2.6                            # 5.2 mm bore for a ~4 mm cable
wall = 1.8
outer_r = bore_r + wall                 # 4.4 mm
slot_w = 3.6                            # snap-in slot, narrower than cable
clip_len = 8.0                          # clip length along the cable
lip_r = 0.5

z_c = base_t + outer_r - 1.0            # ring centre height; ring sinks 1 mm
                                        # into the base so the union fuses

# --- base plate with rounded corners and adhesive-pad recess ---
base = (cq.Workplane("XY")
        .box(base_l, base_w, base_t, centered=(True, True, False))
        .edges("|Z").fillet(2.0))
base = base.cut(cq.Workplane("XY")
                .box(pad_l, pad_w, pad_d, centered=(True, True, False)))

# --- clip ring, axis along Y (cable runs along Y) ---
ring = (cq.Workplane("XZ")
        .center(0, z_c)
        .circle(outer_r)
        .extrude(clip_len / 2, both=True))

# --- bore ---
bore = (cq.Workplane("XZ")
        .center(0, z_c)
        .circle(bore_r)
        .extrude(clip_len, both=True))

# --- snap slot through the top of the ring ---
slot = (cq.Workplane("XY")
        .box(slot_w, clip_len + 2, outer_r + 2, centered=(True, True, False))
        .translate((0, 0, z_c)))

# --- flared lead-in at the slot mouth ---
flare_pts = [(-slot_w / 2, z_c + 3.4),
             (slot_w / 2, z_c + 3.4),
             (slot_w / 2 + 1.4, z_c + outer_r + 0.6),
             (-slot_w / 2 - 1.4, z_c + outer_r + 0.6)]
flare = (cq.Workplane("XZ")
         .polyline(flare_pts).close()
         .extrude(clip_len, both=True))

# --- retention lips just below the mouth (narrow the gap to 2.6 mm) ---
lips = (cq.Workplane("XZ")
        .pushPoints([(slot_w / 2, z_c + 2.4), (-slot_w / 2, z_c + 2.4)])
        .circle(lip_r)
        .extrude(clip_len / 2, both=True))

result = base.union(ring).cut(bore).cut(slot).cut(flare).union(lips)