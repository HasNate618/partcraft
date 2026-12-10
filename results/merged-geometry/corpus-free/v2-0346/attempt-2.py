import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 180.0, 100.0, 30.0     # footprint + height of each half
T, F = 2.4, 2.4                  # wall / floor thickness
R = 6.0                          # outer corner radius
DIV = 1.6                        # compartment divider thickness
NCOL, NROW = 4, 2
GAP = 2.0                        # free span of the living hinge
CLR = 0.3                        # lid skirt clearance
SK = 1.5                         # lid skirt thickness
SKH = 12.0                       # lid skirt height below the joint


def rbox(w, d, h, z0, r, cx, cy):
    return (cq.Workplane("XY").box(w, d, h, centered=(True, True, False))
            .edges("|Z").fillet(r).translate((cx, cy, z0)))


def tray(w, d, h, z0, r, wall, floor, cx, cy, open_down=False):
    outer = rbox(w, d, h, z0, r, cx, cy)
    ri = max(r - wall, 0.6)
    if open_down:   # floor at the TOP  (lid, drawn in its closed position)
        cav = rbox(w - 2 * wall, d - 2 * wall, h - floor + 2.0, z0 - 2.0, ri, cx, cy)
    else:           # floor at the bottom (base)
        cav = rbox(w - 2 * wall, d - 2 * wall, h, z0 + floor, ri, cx, cy)
    return outer.cut(cav)


# =============== base half ===============
base = tray(L, W, H, 0.0, R, T, F, 0.0, W / 2.0)

# compartment dividers
divs = None
x0, x1 = -L / 2.0 + T, L / 2.0 - T
y0, y1 = T, W - T
ztop, zbot = H - 0.5, F - 0.6
for k in range(1, NCOL):
    xk = x0 + k * (x1 - x0) / NCOL
    p = (cq.Workplane("XY")
         .box(DIV, (y1 - y0) + 2.0, ztop - zbot, centered=(True, True, False))
         .translate((xk, (y0 + y1) / 2.0, zbot)))
    divs = p if divs is None else divs.union(p)
for k in range(1, NROW):
    yk = y0 + k * (y1 - y0) / NROW
    p = (cq.Workplane("XY")
         .box((x1 - x0) + 2.0, DIV, ztop - zbot, centered=(True, True, False))
         .translate(((x0 + x1) / 2.0, yk, zbot)))
    divs = divs.union(p)
base = base.union(divs)

# latch groove in the outside of the front wall
base = base.cut(cq.Workplane("XY").box(164, 1.8, 3.2).translate((0, 100.1, 20.5)))

# =============== lid half (drawn closed, folded flat afterwards) ===============
lid = tray(L, W, H, H, R, T, F, 0.0, W / 2.0, open_down=True)

# over-lip skirt on front + both sides (open at the hinge)
sk = rbox(L + 2 * SK, W + 2 * SK, SKH, H - SKH, R + SK, 0.0, W / 2.0)
sk = sk.edges("<Z").chamfer(SK)
sk = sk.cut(rbox(L + 2 * CLR, W + 2 * CLR, SKH + 2.0, H - SKH - 1.0, R + CLR, 0.0, W / 2.0))
sk = sk.intersect(cq.Workplane("XY").box(400, 400, 100, centered=(False, False, False))
                  .translate((-200, 0, -10)))
lid = lid.union(sk)

# snap bead on the inside of the front skirt
bead = (cq.Workplane("XY").box(160, 1.05, 2.6, centered=(True, True, False))
        .edges("|X").chamfer(0.4)
        .translate((0, 99.875, 19.2)))
lid = lid.union(bead)

# fold the lid 180 deg about the hinge line (y = -GAP/2, z = H) -> flat print layout
lid = lid.rotate((0, -GAP / 2.0, H), (1, -GAP / 2.0, H), 180)

# =============== living hinge straps ===============
straps = None
for xc in (-65.0, 65.0):
    s = (cq.Workplane("XY").box(30, GAP + 3.2, 0.5, centered=(True, True, False))
         .translate((xc, -GAP / 2.0, H - 0.5)))
    straps = s if straps is None else straps.union(s)

result = base.union(lid).union(straps)