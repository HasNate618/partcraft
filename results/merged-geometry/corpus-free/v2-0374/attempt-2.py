import cadquery as cq

# ---------------------------------------------------------------------------
# Drawer divider frame: 280 x 180 x 45 mm, 2 mm walls, 12 open compartments
# Grid: 4 bays along X (280) x 3 bays along Y (180)
#   -> compartment size  (280 - 5*2)/4 = 67.5  x  (180 - 4*2)/3 = 57.33 mm
# All walls vertical -> prints flat, zero overhangs, no supports.
# ---------------------------------------------------------------------------
L = 280.0   # overall length  (X)
W = 180.0   # overall width   (Y)
H = 45.0    # overall height  (Z)
T = 2.0     # wall thickness

NX = 4      # compartments along X
NY = 3      # compartments along Y
R = 4.0     # inside corner radius of each compartment (vertical edge fillet)

cl = (L - (NX + 1) * T) / NX     # 67.5 mm
cw = (W - (NY + 1) * T) / NY     # 57.333 mm

# Outer body: box standing on the build plate, open top and bottom after cut
frame = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))


def pocket(x, y):
    """Rounded-rectangle through-cutter for one compartment."""
    sk = cq.Sketch().rect(cl, cw).vertices().fillet(R)
    return (cq.Workplane("XY")
            .placeSketch(sk)
            .extrude(H + 2.0)
            .translate((x, y, -1.0)))


tool = None
for i in range(NX):
    for j in range(NY):
        x = -L / 2 + T + cl / 2 + i * (cl + T)
        y = -W / 2 + T + cw / 2 + j * (cw + T)
        p = pocket(x, y)
        tool = p if tool is None else tool.union(p)

result = frame.cut(tool).clean()