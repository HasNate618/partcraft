import cadquery as cq

# ---------------- parameters (mm) ----------------
floor_t = 2.5            # base thickness
wall_t = 3.0             # outer wall thickness
rim_h = 11.0             # wall height above the floor
H = floor_t + rim_h      # overall height

aa_w, aaa_w = 15.6, 11.4          # channel widths (AA 14.5 dia, AAA 10.5 dia + play)
aa_slot_l = 50.5 + 3.0            # AA length 50.5 + axial play
aaa_slot_l = 44.5 + 3.0           # AAA length 44.5 + axial play
div_t, mid_div = 1.8, 2.4         # divider / mid divider thickness
corner_r = 6.0
chamf = 0.5
n_aa, n_aaa = 4, 3

# ---------------- derived ----------------
inner_y = n_aa * aa_w + (n_aa - 1) * div_t + mid_div + n_aaa * aaa_w + (n_aaa - 1) * div_t
outer_y = inner_y + 2 * wall_t
outer_x = aa_slot_l + 2 * wall_t

# ---------------- blank ----------------
body = cq.Workplane("XY").box(outer_x, outer_y, H, centered=(False, False, False))
body = body.edges("|Z").fillet(corner_r)

# ---------------- channel centre positions ----------------
y = wall_t
aa_c, aaa_c = [], []
for i in range(n_aa):
    aa_c.append(y + aa_w / 2.0)
    y += aa_w
    if i < n_aa - 1:
        y += div_t
y += mid_div
for j in range(n_aaa):
    aaa_c.append(y + aaa_w / 2.0)
    y += aaa_w
    if j < n_aaa - 1:
        y += div_t


def pocket(x0, length, yc, w):
    """open-bottom-to-floor box cutter for one battery channel"""
    return (cq.Workplane("XY")
            .box(length, w, rim_h + 2.0, centered=(False, False, False))
            .translate((x0, yc - w / 2.0, floor_t)))


for yc in aa_c:
    body = body.cut(pocket(wall_t, aa_slot_l, yc, aa_w))
for yc in aaa_c:
    body = body.cut(pocket(wall_t, aaa_slot_l, yc, aaa_w))

# soften the inside corners of every channel (floor-to-wall fillet) and the rim
body = body.edges(cq.selectors.BoxSelector(
    (wall_t - 1, wall_t - 1, floor_t - 0.4),
    (outer_x - 1, outer_y - 1, floor_t + 0.6))).fillet(1.0)
body = body.edges(">Z").chamfer(chamf)
body = body.edges("|Z").fillet(1.5)

result = body