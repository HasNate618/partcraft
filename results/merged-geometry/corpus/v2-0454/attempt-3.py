import cadquery as cq

# ---- parameters (mm) ----
W, D, H = 400.0, 250.0, 80.0      # overall width (X), depth (Y), height (Z)
PLATE_T = 5.0                     # top plate thickness
WALL_T  = 25.0                    # side wall thickness (X)
CUB_W, CUB_H = 60.0, 40.0         # cubby width (Y) x height (Z)
DIV     = 6.0                     # vertical divider between cubbies
F       = 3.0                     # edge fillet radius

# ---- top plate (full footprint, z = 75..80) ----
plate = cq.Workplane("XY").box(W, D, PLATE_T).translate((0, 0, H - PLATE_T / 2.0))

# ---- two solid side walls, full height 0..80, flush with plate edges ----
wall_l = cq.Workplane("XY").box(WALL_T, D, H).translate((-(W - WALL_T) / 2.0, 0, H / 2.0))
wall_r = cq.Workplane("XY").box(WALL_T, D, H).translate(((W - WALL_T) / 2.0, 0, H / 2.0))
body = plate.union(wall_l).union(wall_r)

# ---- 3 mm fillets: outer vertical corners + top perimeter ----
corner_edges = body.edges("|Z").filter(lambda e: abs(e.Center().x) > W / 2.0 - 1.0)
body = corner_edges.fillet(F)

top_edges = body.faces(">Z").edges()
body = top_edges.fillet(F)

# ---- three cubbies in each side wall (row along Y, through the wall in X) ----
row = 3 * CUB_W + 2 * DIV                       # 192
y0 = -(row / 2.0) + CUB_W / 2.0                 # centre of first cubby
zc = (H - PLATE_T) / 2.0                        # centred on the wall below the plate
for i in range(3):
    yc = y0 + i * (CUB_W + DIV)
    body = body.cut(cq.Workplane("XY").box(W + 10, CUB_W, CUB_H).translate((0, yc, zc)))

# 3 mm fillets around the cubby openings (outer and inner wall faces)
def is_cubby_edge(e):
    c = e.Center()
    on_face = abs(abs(c.x) - W / 2.0) < 0.6 or abs(abs(c.x) - (W / 2.0 - WALL_T)) < 0.6
    in_row = abs(c.y) < row / 2.0 + 1.0
    in_col = zc - CUB_H / 2.0 - 1.0 < c.z < zc + CUB_H / 2.0 + 1.0
    return on_face and in_row and in_col

body = body.edges().filter(is_cubby_edge).fillet(F)

result = body

print("volume", result.val().Volume())
print("bbox", result.val().BoundingBox())