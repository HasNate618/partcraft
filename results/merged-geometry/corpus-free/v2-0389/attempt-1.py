import cadquery as cq

L, W, H = 250.0, 120.0, 35.0   # length (X), width (Y), height (Z)
T_OUT = 3.0                    # outer frame thickness
T_IN = 2.0                     # internal divider thickness
NX, NY = 3, 2                  # 3 cells along X, 2 cells along Y  -> 2 x 3 grid

# ---- outer frame (open top and bottom) ----
outer = cq.Workplane("XY").box(L, W, H)
inner = cq.Workplane("XY").box(L - 2 * T_OUT, W - 2 * T_OUT, H + 2)
frame = outer.cut(inner)

ix = L - 2 * T_OUT              # interior span in X
iy = W - 2 * T_OUT              # interior span in Y

# ---- dividers perpendicular to X (NX-1 of them) ----
cell_x = (ix - (NX - 1) * T_IN) / NX
x0 = -ix / 2 + T_IN / 2 + cell_x     # centre of first divider
for i in range(NX - 1):
    frame = frame.union(
        cq.Workplane("XY").box(T_IN, iy, H).translate((x0 + i * (cell_x + T_IN), 0, 0))
    )

# ---- dividers perpendicular to Y (NY-1 of them) ----
cell_y = (iy - (NY - 1) * T_IN) / NY
y0 = -iy / 2 + T_IN / 2 + cell_y
for j in range(NY - 1):
    frame = frame.union(
        cq.Workplane("XY").box(ix, T_IN, H).translate((0, y0 + j * (cell_y + T_IN), 0))
    )

result = frame.clean()