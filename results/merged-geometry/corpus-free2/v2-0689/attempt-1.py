import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 200.0, 130.0, 50.0      # overall width (X), depth (Y), height (Z)
t, ft = 2.0, 3.0                  # wall thickness, floor thickness
r_out, r_in = 8.0, 6.0            # outer / inner corner radius
n_cols = 3                        # pockets across
notch_r = 18.0                    # finger scallop radius

inner_w = W - 2.0 * t             # 196
inner_d = D - 2.0 * t             # 126
col = (inner_w - (n_cols - 1.0) * t) / n_cols    # 64 pocket width
row = (inner_d - t) / 2.0                        # 62 pocket depth
half_w, half_d = inner_w / 2.0, inner_d / 2.0    # 98, 63

# ---------------- outer shell ----------------
body = (cq.Workplane("XY")
        .box(W, D, H, centered=(True, True, False))
        .edges("|Z").fillet(r_out))

# hollow out: leaves 3 mm floor and 2 mm walls with matching inner radius
pocket = (cq.Workplane("XY").workplane(offset=ft)
          .rect(inner_w, inner_d).extrude(H)
          .edges("|Z").fillet(r_in))
body = body.cut(pocket)

# ---------------- dividing walls ----------------
divs = []
# two longitudinal dividers splitting the width into 3 columns
for i in range(n_cols - 1):
    x = -half_w + (i + 1) * col + i * t + t / 2.0
    divs.append(cq.Workplane("XY").box(t, inner_d + 2.0, H).translate((x, 0, H / 2.0)))
# one transverse divider splitting the depth into 2 rows
divs.append(cq.Workplane("XY").box(inner_w + 2.0, t, H).translate((0, 0, H / 2.0)))
for d in divs:
    body = body.union(d)

# ---------------- finger scallops ----------------
centers = [-half_w + col / 2.0 + i * (col + t) for i in range(n_cols)]   # -66, 0, 66
cutters = []
for cx in centers:
    # scoop in the front lip
    cutters.append(cq.Solid.makeCylinder(notch_r, 10.0,
                                         cq.Vector(cx, -half_d - 6.0, H),
                                         cq.Vector(0, 1, 0)))
    # scoop through the transverse divider (serves both rows)
    cutters.append(cq.Solid.makeCylinder(notch_r, 4.0,
                                         cq.Vector(cx, -2.0, H),
                                         cq.Vector(0, 1, 0)))
for c in cutters:
    body = body.cut(c)

result = body