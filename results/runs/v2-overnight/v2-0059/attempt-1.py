import cadquery as cq

# L bracket: two 60 x 60 mm legs, 5 mm thick, 40 mm wide spine (width in Y)
# Gussets: 3 mm thick triangular ribs at both side edges of the inside corner
# Holes: four 5.5 mm through holes per leg on a 20 mm square pattern,
#        counterbored 10 mm dia x 3 mm deep on the outer faces.

L = 60.0   # leg length
T = 5.0    # leg thickness
W = 40.0   # spine / bracket width
G = 20.0   # gusset leg length
GT = 3.0   # gusset thickness
HD = 5.5   # hole diameter
CBD = 10.0 # counterbore diameter
CBDEP = 3.0
P = 20.0   # hole pattern spacing (square)

# Two legs forming the L (inner corner at x=T, z=T)
leg_h = cq.Workplane("XY").box(L, W, T, centered=False)          # horizontal leg, outer face z=0
leg_v = cq.Workplane("XY").box(T, W, L, centered=False)          # vertical leg, outer face x=0
result = leg_h.union(leg_v)

# Triangular gussets filling the inside corner, one at each side edge
gusset = (
    cq.Workplane("XZ")
    .polyline([(T, T), (T + G, T), (T, T + G)])
    .close()
    .extrude(GT)  # extrudes along -Y
)
g1 = gusset.translate((0, GT, 0))    # occupies y = 0..3
g2 = gusset.translate((0, W, 0))     # occupies y = 37..40
result = result.union(g1).union(g2)

# Hole centres on 20 mm square patterns, centred on each leg face
half = P / 2.0
cx, cy = L / 2.0, W / 2.0            # horizontal leg face centre (x=30, y=20)
cz = L / 2.0                          # vertical leg face centre (z=30)

# Horizontal leg: holes through Z, counterbore on outer (bottom) face z=0
for dx in (-half, half):
    for dy in (-half, half):
        x, y = cx + dx, cy + dy
        result = result.cut(
            cq.Workplane("XY").center(x, y).circle(HD / 2).extrude(T)
        )
        result = result.cut(
            cq.Workplane("XY").center(x, y).circle(CBD / 2).extrude(CBDEP)
        )

# Vertical leg: holes through X, counterbore on outer face x=0
for dy in (-half, half):
    for dz in (-half, half):
        y, z = cy + dy, cz + dz
        result = result.cut(
            cq.Workplane("YZ").center(y, z).circle(HD / 2).extrude(T)
        )
        result = result.cut(
            cq.Workplane("YZ").center(y, z).circle(CBD / 2).extrude(CBDEP)
        )

print(result.val().isValid())
print(result.val().BoundingBox())