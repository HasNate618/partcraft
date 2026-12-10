import cadquery as cq

L = 200.0
W = 140.0
H = 40.0
T = 2.0      # wall / partition thickness
F = 2.0      # floor thickness
R = 5.0      # outer corner radius
NX, NY = 3, 2

# --- outer shell: 200 x 140 x 40 with 5 mm vertical corner radii
outer = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
outer = outer.edges("|Z").fillet(R)

inner_x = L - 2 * T
inner_y = W - 2 * T

# --- cavity: open top, 2 mm floor, 3 mm inner corner radii (concentric with R5)
cavity = (
    cq.Workplane("XY")
    .workplane(offset=F)
    .box(inner_x, inner_y, H - F, centered=(True, True, False))
    .edges("|Z").fillet(R - T)
)

body = outer.cut(cavity)

# --- compartment pitch from the stated envelope
comp_x = (inner_x - (NX - 1) * T) / NX
comp_y = (inner_y - (NY - 1) * T) / NY

part_h = H - F + 0.4   # slight overlap into floor for a clean fuse

parts = []
for i in range(NX - 1):
    cx = -inner_x / 2 + comp_x + T / 2 + i * (comp_x + T)
    parts.append(
        cq.Workplane("XY").workplane(offset=F - 0.4)
        .box(T, inner_y + 1.0, part_h, centered=(True, True, False))
        .translate((cx, 0, 0))
    )
for j in range(NY - 1):
    cy = -inner_y / 2 + comp_y + T / 2 + j * (comp_y + T)
    parts.append(
        cq.Workplane("XY").workplane(offset=F - 0.4)
        .box(inner_x + 1.0, T, part_h, centered=(True, True, False))
        .translate((0, cy, 0))
    )

for p in parts:
    body = body.union(p)

result = body