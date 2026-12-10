import cadquery as cq

# ---- global dimensions (mm) ----
L, W, H = 220.0, 120.0, 60.0      # outer length, width, height
WALL, FLOOR = 2.0, 2.0            # wall and floor thickness
CR = 6.0                          # outer corner radius
PART = 2.0                        # partition thickness
PART_H = 52.0                     # partition height above the floor
NCOL, NROW = 4, 2                 # 4 x 2 = 8 compartments

IN_L = L - 2 * WALL               # 216 inner length
IN_W = W - 2 * WALL               # 116 inner width

# ---- open-top shell ----
outer = (cq.Workplane("XY")
         .rect(L, W).extrude(H)
         .edges("|Z").fillet(CR))

cavity = (cq.Workplane("XY")
          .workplane(offset=FLOOR)
          .rect(IN_L, IN_W).extrude(H)
          .edges("|Z").fillet(CR - WALL))

body = outer.cut(cavity)

# ---- equal compartment grid (interior cleared area divided evenly) ----
cell_x = (IN_L - (NCOL - 1) * PART) / NCOL      # 52.5
cell_y = (IN_W - (NROW - 1) * PART) / NROW      # 57.0

# transverse dividers (run across the width, 3 of them)
for i in range(NCOL - 1):
    x = -IN_L / 2 + cell_x + PART / 2 + i * (cell_x + PART)
    p = (cq.Workplane("XY")
         .box(PART, IN_W + 2, PART_H, centered=(True, True, False))
         .translate((x, 0, FLOOR)))
    body = body.union(p)

# longitudinal divider (runs the length, 1 of them), in two halves so it
# butts cleanly against the transverse dividers
y = 0.0
p = (cq.Workplane("XY")
     .box(2 * (cell_x + PART / 2) + 4 * PART, PART, PART_H,
          centered=(True, True, False))
     .translate((0, y, FLOOR)))
# full length divider overlapped 1 mm into the end walls
p = (cq.Workplane("XY")
     .box(IN_L + 2, PART, PART_H, centered=(True, True, False))
     .translate((0, y, FLOOR)))
body = body.union(p)

result = body.clean()