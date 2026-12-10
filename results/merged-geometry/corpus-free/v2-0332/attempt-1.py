import cadquery as cq

# --- parameters (mm) ---
W      = 200.0   # outer width  (X)
D      = 150.0   # outer depth  (Y)
H      = 65.0    # wall height
T      = 3.0     # wall thickness
R      = 6.0     # outer/inner corner radius
COLS   = 3       # compartments across X
ROWS   = 2       # compartments across Y

inner_w = W - 2*T
inner_d = D - 2*T
cell_w  = (inner_w - (COLS-1)*T) / COLS
cell_d  = (inner_d - (ROWS-1)*T) / ROWS

# --- outer frame (a hollow rectangular tube, open top and bottom) ---
frame = (
    cq.Workplane("XY")
    .rect(W, D)
    .rect(W - 2*T, D - 2*T)
    .extrude(H)
)
frame = frame.edges("|Z").fillet(R)

parts = [frame]

# --- internal walls running in Y (divide the X axis) ---
for i in range(COLS - 1):
    x = -W/2 + T + cell_w + T/2 + i*(cell_w + T)
    parts.append(
        cq.Workplane("XY").box(T, D, H).translate((x, 0, H/2))
    )

# --- internal walls running in X (divide the Y axis) ---
for j in range(ROWS - 1):
    y = -D/2 + T + cell_d + T/2 + j*(cell_d + T)
    parts.append(
        cq.Workplane("XY").box(W, T, H).translate((0, y, H/2))
    )

# --- fuse into one lattice ---
result = parts[0]
for p in parts[1:]:
    result = result.union(p)
result = result.clean()

# --- soften the top rim for fingertips ---
result = result.faces(">Z").edges().fillet(1.0)

result = result.clean()