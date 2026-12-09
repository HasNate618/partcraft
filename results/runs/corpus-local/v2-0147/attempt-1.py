import cadquery as cq

# ---------------- parameters (mm) ----------------
n_keys      = 4        # number of key channels
slot_w      = 2.7      # clearance across the key thickness
slot_h      = 10.0     # clearance across the key blade height
wall        = 1.4      # thickness of divider walls
L           = 62.0     # overall length (along the key blade)
H           = 13.0     # overall height (across the blade)
mouth       = -2.0     # where the pocket opening sits (outside the body)
x_end       = 44.0     # how far the blade pocket reaches inside
funnel_len  = 5.0      # length of the lead-in flare
funnel_grow = 0.8      # total widening of the flare at the mouth
ring_d      = 4.0      # lanyard hole diameter

W    = n_keys * slot_w + (n_keys + 1) * wall
step = slot_w + wall

# ---------------- outer body ----------------
# rounded-rectangle cross-section in the Y-Z plane, extruded along X (0..L)
body = (
    cq.Workplane("YZ")
    .rect(W, H)
    .extrude(L)
    .edges("|X")
    .fillet(3.2)
)

# ---------------- key channels ----------------
cutter = None
for i in range(n_keys):
    y = (i - (n_keys - 1) / 2.0) * step

    pocket = (
        cq.Workplane("XY")
        .box(x_end - mouth, slot_w, slot_h)
        .translate(((x_end + mouth) / 2.0, y, 0))
    )
    funnel = (
        cq.Workplane("XY")
        .box(funnel_len, slot_w + funnel_grow, slot_h + funnel_grow)
        .translate((mouth + funnel_len / 2.0, y, 0))
    )
    cutter = pocket.union(funnel) if cutter is None else cutter.union(pocket).union(funnel)

# ---------------- lanyard hole ----------------
ring_hole = (
    cq.Workplane("XY")
    .center(L - 10.0, 0)
    .circle(ring_d / 2.0)
    .extrude(2 * H)
    .translate((0, 0, -H))
)

result = body.cut(cutter).cut(ring_hole)