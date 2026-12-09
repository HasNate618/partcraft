import cadquery as cq

# ---- dimensions (mm) -------------------------------------------------
W, D, H = 90.0, 60.0, 50.0      # overall envelope
corner_r = 8.0                  # rounded vertical corners
top_r = 3.0                     # softened top rim
bore_d = 28.0                   # brush handle bore
bore_depth = 35.0               # bore depth from top
bore_x = 21.0                   # bore centres (+/-) -> 10 mm side wall
slot_w, slot_l = 10.0, 24.0     # drainage slot in each bore floor
notch_w, notch_d, notch_h = 20.0, 10.0, 14.0   # rear cable notch

# ---- main body -------------------------------------------------------
body = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))
body = body.edges("|Z").fillet(corner_r)
body = body.faces(">Z").edges().fillet(top_r)

# ---- handle bores + drainage slots ----------------------------------
for x in (-bore_x, bore_x):
    # 28 dia x 35 deep blind bore, open at the top
    body = body.cut(
        cq.Workplane("XY").workplane(offset=H - bore_depth)
        .center(x, 0).circle(bore_d / 2).extrude(bore_depth + 1.0)
    )
    # 10 mm wide drainage slot through the bore floor to the underside
    body = body.cut(
        cq.Workplane("XY").workplane(offset=-1.0)
        .center(x, 0).rect(slot_w, slot_l).extrude(H - bore_depth + 2.0)
    )

# ---- rear cable notch (20 mm wide) ----------------------------------
body = body.cut(
    cq.Workplane("XY").workplane(offset=-1.0)
    .center(0, D / 2 - notch_d / 2 + 0.5)
    .rect(notch_w, notch_d + 1.0).extrude(notch_h + 1.0)
)

result = body