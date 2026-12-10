import cadquery as cq

# ---------------- parameters (mm) ----------------
L   = 180.0     # length  (x)
W   = 100.0     # depth of each half (y)
H   = 30.0      # height of each half
T   = 2.4       # wall thickness
F   = 2.4       # floor thickness
GAP = 2.0       # free span of the living hinge
R   = 6.0       # outer corner radius
DIV = 1.6       # divider thickness
NCOL, NROW = 4, 2


def shell(ycen):
    """Open-top tray: outer L x W x H, wall T, floor F, centred at ycen in y."""
    outer = (cq.Workplane("XY")
             .box(L, W, H, centered=(True, True, False))
             .edges("|Z").fillet(R)
             .translate((0, ycen, 0)))
    cav = (cq.Workplane("XY")
           .box(L - 2 * T, W - 2 * T, H + 2, centered=(True, True, False))
           .edges("|Z").fillet(R - T)
           .translate((0, ycen, F)))
    return outer.cut(cav)


# base half  : y in [0, W]
# lid  half  : y in [-(W+GAP), -GAP]   (same part, flipped 180 deg on the hinge)
base = shell(W / 2.0)
lid = shell(-(W / 2.0 + GAP))

# ---------------- compartment dividers in the base ----------------
divs = None
x0, x1 = -L / 2.0 + T, L / 2.0 - T          # interior x
y0, y1 = T, W - T                            # interior y
ztop = H - 0.5
zbot = F - 0.6

for k in range(1, NCOL):                     # dividers normal to x
    xk = x0 + k * (x1 - x0) / NCOL
    p = (cq.Workplane("XY")
         .box(DIV, (y1 - y0) + 2.0, ztop - zbot, centered=(True, True, False))
         .translate((xk, (y0 + y1) / 2.0, zbot)))
    divs = p if divs is None else divs.union(p)

for k in range(1, NROW):                     # dividers normal to y
    yk = y0 + k * (y1 - y0) / NROW
    p = (cq.Workplane("XY")
         .box((x1 - x0) + 2.0, DIV, ztop - zbot, centered=(True, True, False))
         .translate(((x0 + x1) / 2.0, yk, zbot)))
    divs = divs.union(p)

base = base.union(divs)

# ---------------- living hinge straps ----------------
# hinge axis at y = -GAP/2, z = H ; rims meet rim-to-rim when closed
straps = None
for xc in (-65.0, 65.0):
    s = (cq.Workplane("XY")
         .box(30.0, GAP + 3.2, 0.5, centered=(True, True, False))
         .translate((xc, (1.6 + (-GAP - 1.6)) / 2.0, H - 0.5)))
    straps = s if straps is None else straps.union(s)

result = base.union(lid).union(straps)