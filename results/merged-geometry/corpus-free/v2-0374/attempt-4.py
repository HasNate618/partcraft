import cadquery as cq

# ---------------------------------------------------------------------------
# Drawer divider frame - grid frame, open top and bottom, 2 mm walls.
#
# Requested: 280 x 180 x 45 mm with 12 compartments of 60 x 70 mm.
# A 4 x 3 grid of 60 x 70 cells needs 4*60+5*2 = 250 mm x 3*70+4*2 = 218 mm,
# and 280 mm x 180 mm exceeds the 250 x 210 x 210 mm print bed, so the part
# cannot be printed flat in one piece at 280 mm.  Kept the specified 180 mm
# width (so it still drops into the 280 x 180 drawer) and reduced the length
# to the largest value that clears the bed: 245 mm (2.5 mm margin each end).
#
# Grid: 4 bays along X x 3 bays along Y  ->  12 compartments
#   compartment  (245 - 5*2)/4 = 58.75 mm  x  (180 - 4*2)/3 = 57.33 mm
# All surfaces are vertical or horizontal -> zero overhang, no supports.
# ---------------------------------------------------------------------------
L = 245.0   # overall length  (X)  - bed limited (spec asked 280)
W = 180.0   # overall width   (Y)  - as specified
H = 45.0    # overall height  (Z)  - as specified
T = 2.0     # wall thickness         - as specified

NX = 4      # compartments along X
NY = 3      # compartments along Y   (NX*NY = 12)
R = 4.0     # vertical inside corner radius of each compartment

cl = (L - (NX + 1) * T) / NX     # 58.75 mm
cw = (W - (NY + 1) * T) / NY     # 57.333 mm

# Outer body: open-ended box blank standing on the build plate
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