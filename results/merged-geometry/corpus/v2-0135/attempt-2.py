import cadquery as cq

# ---------------- dimensions (mm) ----------------
L        = 216.0   # front-to-back depth (shoe length direction)
W        = 204.0   # width: a pair sits side by side
FLOOR_T  = 6.0
BACK_T   = 10.0
BACK_H   = 58.0
SIDE_T   = 8.0
SIDE_H   = 32.0
DIV_T    = 6.0
DIV_H    = 26.0
DIV_X0   = 10.0
DIV_X1   = 176.0
LIP_T    = 10.0
LIP_H    = 16.0

def box(x0, y0, z0, dx, dy, dz):
    return (cq.Workplane("XY")
            .box(dx, dy, dz, centered=(False, False, False))
            .translate((x0, y0, z0)))

# ---------------- base plate ----------------
part = box(0, 0, 0, L, W, FLOOR_T)

# ---------------- tall back wall (heel stop), rounded corners ----------------
back = box(0, 0, 0, BACK_T, W, BACK_H).edges("|Z").fillet(4.0)
part = part.union(back)

# ---------------- side walls ----------------
sl = box(0, 0, 0, L, SIDE_T, SIDE_H).edges("|X and >Z").fillet(3.0)
sr = box(0, W - SIDE_T, 0, L, SIDE_T, SIDE_H).edges("|X and >Z").fillet(3.0)
part = part.union(sl).union(sr)

# ---------------- centre divider: one shoe each side of it ----------------
div = (box(DIV_X0, (W - DIV_T) / 2.0, 0, DIV_X1 - DIV_X0, DIV_T, DIV_H)
       .edges("|X and >Z").fillet(2.5))
part = part.union(div)

# ---------------- low front lip so the toes cannot slide out ----------------
lip = box(L - LIP_T, 0, 0, LIP_T, W, LIP_H).edges("|Y and >Z").fillet(3.0)
part = part.union(lip)

# ---------------- vent / drainage slots through the floor ----------------
SLOT_L, SLOT_W = 70.0, 6.0
xs = [60.0, 156.0]
ys = [18.0, 38.0, 58.0, 78.0, 115.0, 135.0, 155.0, 175.0]
for xc in xs:
    for yc in ys:
        part = part.cut(box(xc - SLOT_L / 2.0, yc - SLOT_W / 2.0, -1.0,
                            SLOT_L, SLOT_W, FLOOR_T + 2.0))

# ---------------- vertical dovetail: key on the left, groove on the right ----------------
ZC, ZH = 5.0, 27.0          # dovetail starts 5 mm up, open at the top
XC     = 108.0              # centred along the depth
HN, HW = 7.0, 10.0          # half-width at root / at tip
D      = 4.0                # engagement depth

tongue = (cq.Workplane("XY").workplane(offset=ZC)
          .polyline([(XC - HN, 0.0), (XC - HW, -D), (XC + HW, -D), (XC + HN, 0.0)])
          .close().extrude(ZH))
part = part.union(tongue)

groove = (cq.Workplane("XY").workplane(offset=ZC)
          .polyline([(XC - HN, W), (XC + HN, W), (XC + HW, W - D), (XC - HW, W - D)])
          .close().extrude(ZH))
part = part.cut(groove)

result = part.clean()