import cadquery as cq

# ---------------- parameters (mm) ----------------
n_slots   = 4        # number of cutting boards it holds
slot_w    = 24.0     # slot width (fits boards up to ~22 mm thick)
fin_t     = 10.0     # fin (divider) thickness
length    = 190.0    # depth of the slots, along the board's bottom edge
base_t    = 8.0      # solid base plate thickness
fin_h     = 55.0     # fin height above the base -> total H = 63
top_r     = 4.0      # rounded fin tops
drain_r   = 4.0      # drainage holes in the slot floors

total_w = n_slots * slot_w + (n_slots + 1) * fin_t   # 146
H       = base_t + fin_h

# ---------------- body ----------------
body = cq.Workplane("XY").box(total_w, length, H, centered=(True, True, False))

# ---------------- cut the slots ----------------
slot_centers = []
x0 = -total_w / 2 + fin_t
for j in range(n_slots):
    cx = x0 + slot_w / 2 + j * (slot_w + fin_t)
    slot_centers.append(cx)
    cutter = (
        cq.Workplane("XY")
        .box(slot_w, length + 2, fin_h + 1, centered=(True, True, False))
        .translate((cx, 0, base_t))
    )
    body = body.cut(cutter)

# ---------------- drainage holes through the base of each slot ----------------
for cx in slot_centers:
    for y in (-60.0, 0.0, 60.0):
        hole = (
            cq.Workplane("XY")
            .center(cx, y)
            .circle(drain_r)
            .extrude(base_t + 2)
            .translate((0, 0, -1))
        )
        body = body.cut(hole)

# ---------------- soften the rail tops ----------------
body = body.edges(">Z").fillet(top_r)

# ---------------- soften the outer vertical corners of the base ----------------
body = body.edges(
    cq.selectors.BoxSelector(
        (-total_w / 2 - 1, -length / 2 - 1, -1),
        (total_w / 2 + 1, length / 2 + 1, base_t + fin_h + 1),
    )
).fillet(0.0001) if False else body

result = body