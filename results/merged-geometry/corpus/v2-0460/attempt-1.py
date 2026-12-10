import cadquery as cq

# ---- parameters (mm) ----
W, D, H = 300.0, 100.0, 120.0   # overall width / depth / height
BT = 6.0                        # back panel thickness
T = 5.0                         # side wall, shelf, lip, rib thickness
SD = 40.0                       # bottom shelf depth (from back panel front face)
LH = 25.0                       # front lip height
RH = 15.0                       # divider rib height above shelf top
RP = 100.0                      # divider rib pitch
R = 4.5                         # corner radius (fits inside 5 mm wall)

yb = D - BT                    # 94 = front face of back panel
ys = yb - SD                   # 54 = front edge of bottom shelf

# ---- back panel (y 94..100) ----
back = cq.Workplane("XY").box(W, BT, H).translate((W/2, yb + BT/2, H/2))

# ---- side walls (full height, full depth -> 300 x 100 footprint) ----
wallL = cq.Workplane("XY").box(T, yb, H).translate((T/2, yb/2, H/2))
wallR = cq.Workplane("XY").box(T, yb, H).translate((W - T/2, yb/2, H/2))

# ---- bottom shelf (z 0..5, y 54..94) ----
shelf = cq.Workplane("XY").box(W - 2*T, SD, T).translate((W/2, ys + SD/2, T/2))

# ---- front lip (z 0..25, y 54..59) ----
lip = cq.Workplane("XY").box(W - 2*T, T, LH).translate((W/2, ys + T/2, LH/2))

part = back.union(wallL).union(wallR).union(shelf).union(lip)

# ---- divider ribs: 5 mm thick, 15 mm above shelf, at 100 mm pitch ----
for cx in (RP, 2*RP):
    rib = (cq.Workplane("XY").box(T, SD - T, RH + T)
           .translate((cx, ys + T + (SD - T)/2, (RH + T)/2)))
    part = part.union(rib)

# ---- rounded corners: cut the print-plane (XZ) corner edges full depth ----
def ycyl(r, cx, cz):
    return cq.Workplane(obj=cq.Solid.makeCylinder(
        r, 102.0, cq.Vector(cx, -1.0, cz), cq.Vector(0, 1, 0)))

for cx in (0.0, W):
    for cz in (0.0, H):
        sx = 1.0 if cx == 0.0 else -1.0
        sz = 1.0 if cz == 0.0 else -1.0
        ccx, ccz = cx + sx*R, cz + sz*R
        xlo, xhi = (cx - 1.0, ccx) if sx > 0 else (ccx, cx + 1.0)
        zlo, zhi = (cz - 1.0, ccz) if sz > 0 else (ccz, cz + 1.0)
        blk = (cq.Workplane("XY").box(xhi - xlo, 102.0, zhi - zlo)
               .translate(((xlo + xhi)/2, 50.0, (zlo + zhi)/2)))
        part = part.cut(blk.cut(ycyl(R, ccx, ccz)))

result = part