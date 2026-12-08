import cadquery as cq

# --- Two-cell 18650 battery shell, slide-on lid ---
# Cell: 18650 -> 18.6 mm dia, up to 65 mm long
# Cradles: 19 mm dia cylindrical pockets, centers 20 mm apart
# Walls 2.4 mm, base 2 mm, lid tongues 1.2 mm in 1.6 mm grooves

wall = 2.4
base = 2.0
cradle_d = 19.0
spacing = 20.0
cell_len = 65.0

int_len = cell_len + 1.0          # 66 mm internal length
int_wid = spacing + cradle_d + 1.0  # 40 mm internal width
H = base + cradle_d               # 21 mm body height (cradle bottom on base top)
out_len = int_len + 2 * wall      # 70.8
out_wid = int_wid + 2 * wall      # 44.8

# --- Body ---
body = cq.Workplane("XY").box(out_len, out_wid, H, centered=(True, True, False))

# internal cavity (open top)
cavity = (cq.Workplane("XY").box(int_len, int_wid, H, centered=(True, True, False))
          .translate((0, 0, base)))
body = body.cut(cavity)

# two cylindrical cradles, axis along X, bottom tangent to base top
for y in (spacing / 2, -spacing / 2):
    cyl = (cq.Workplane("YZ", origin=(-int_len / 2, y, base + cradle_d / 2))
           .circle(cradle_d / 2).extrude(int_len))
    body = body.cut(cyl)
    # loading slot from cradle up to the top face (cells drop in from above)
    slot = (cq.Workplane("XY").box(cradle_d, int_len, cradle_d / 2 + 1,
                                   centered=(True, True, False))
            .translate((0, y, base + cradle_d / 2)))
    body = body.cut(slot)

# --- Slide grooves in the inner faces of the long walls ---
# groove 1.6 mm wide (Y), 1.2 mm deep into wall, 2 mm tall, open at top and both ends
gr_w = 1.6
gr_d = 1.2
gr_h = 2.0
for y in (int_wid / 2 + gr_w / 2, -(int_wid / 2 + gr_w / 2)):
    groove = (cq.Workplane("XY").box(out_len, gr_w, gr_h, centered=(True, True, False))
              .translate((0, y, H - gr_h)))
    body = body.cut(groove)

# --- Barrel jack opening 12 x 8 mm in the +X end wall ---
jack = (cq.Workplane("XY").box(wall + 2, 12, 8, centered=(True, True, False))
        .translate((out_len / 2, 0, base + 2)))
body = body.cut(jack)

# --- 6 mm wire pass-through at the opposite (-X) corner ---
wire = (cq.Workplane("YZ", origin=(-out_len / 2 - 1, int_wid / 2 - 4, base + 3))
        .circle(3.0).extrude(wall + 2))
body = body.cut(wire)

# --- Slide-on lid: 2 mm plate + two 1.2 mm tongues riding in the grooves ---
lid_t = 2.0
tongue_t = 1.2
tongue_h = 1.8
lid_len = out_len - 0.4
lid = (cq.Workplane("XY").box(lid_len, out_wid, lid_t, centered=(True, True, False))
       .translate((0, 0, H)))
for y in (int_wid / 2 + gr_w / 2, -(int_wid / 2 + gr_w / 2)):
    tongue = (cq.Workplane("XY").box(lid_len - 0.8, tongue_t, tongue_h,
                                     centered=(True, True, False))
              .translate((0, y, H - tongue_h)))
    lid = lid.union(tongue)

result = body.union(lid)