import cadquery as cq

L, W, H = 200.0, 30.0, 18.0      # length, width, total height
t = 2.5                          # base / wall / lid thickness
TW = 1.5                         # living-hinge web thickness
wall_top = H - t                 # 15.5  (walls stop here, lid sits 15.5..18)
inner_half = W / 2 - t           # 12.5  inner face of walls

# ---------------- base + side walls (open ends) ----------------
outer = cq.Workplane("XY").box(L, W, wall_top, centered=(True, True, False))
cavity = (cq.Workplane("XY")
          .box(L + 4, 2 * inner_half, wall_top - t, centered=(True, True, False))
          .translate((0, 0, t)))
body = outer.cut(cavity)

# ---------------- snap recess in the right wall inner face ----------------
recess = (cq.Workplane("XY").box(L + 4, 1.3, 2.4, centered=(True, True, False))
          .translate((0, inner_half + 0.65, 9.8)))     # y 12.5..13.8, z 9.8..12.2
body = body.cut(recess)

# ---------------- lid: full length, hangs on the left, snaps on the right ----
lid = (cq.Workplane("XY").box(L, 26.3, t, centered=(True, True, False))
       .translate((0, -0.85, wall_top)))               # y -14.0..12.3, z 15.5..18

# ---------------- living hinge: 1.5 mm web on the left edge ----------------
hinge_groove = (cq.Workplane("XY").box(L, 2.2, 1.0, centered=(True, True, False))
                .translate((0, -12.9, wall_top + TW)))  # y -14.0..-11.8, z 17..18

# ---------------- snap skirt + barb (free edge) ----------------
skirt = (cq.Workplane("XY").box(L, 1.3, 6.5, centered=(True, True, False))
         .translate((0, 11.65, 9.5)))                  # y 11.0..12.3, z 9.5..16.0
barb = (cq.Workplane("XY").box(L, 1.4, 1.7, centered=(True, True, False))
        .translate((0, 12.9, 10.2)))                   # y 12.2..13.6, z 10.2..11.9

# ---------------- assemble ----------------
result = body.union(lid).union(skirt).union(barb)
result = result.cut(hinge_groove)

# ---------------- two 4 mm mounting holes, 170 mm apart, in the base -------
holes = (cq.Workplane("XY")
         .pushPoints([(-85.0, 0.0), (85.0, 0.0)])
         .circle(2.0)
         .extrude(3.1)
         .translate((0, 0, -0.5)))
result = result.cut(holes)

result = result.clean()