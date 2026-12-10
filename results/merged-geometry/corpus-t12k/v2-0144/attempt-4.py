import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 242.0, 190.0, 200.0      # outer footprint and height
T = 9.0                             # frame wall thickness
CR = 36.0                           # outer corner radius
BOT_H, TOP_H = 18.0, 20.0           # bottom / top band heights
WIN = 9.0                           # straight wall kept beside each window
SLOT_W, SLOT_D = 6.0, 9.0           # bag tuck slot width / depth

# ---------------- main cage tube ----------------
outer = (cq.Workplane("XY")
         .box(L, W, H, centered=(True, True, False))
         .edges("|Z").fillet(CR))

inner = (cq.Workplane("XY")
         .box(L - 2 * T, W - 2 * T, H + 2, centered=(True, True, False))
         .translate((0, 0, -1))
         .edges("|Z").fillet(CR - T))

frame = outer.cut(inner)

# ---------------- side windows, leaving 4 corner posts ----------------
z_lo, z_hi = BOT_H - 3.0, H - TOP_H + 3.0
zc, zh = (z_lo + z_hi) / 2.0, (z_hi - z_lo)

def window(xlen, ylen, dx, dy):
    return (cq.Workplane("XY")
            .box(xlen, ylen, zh, centered=(True, True, True))
            .translate((dx, dy, zc)))

# front / back windows (long walls)
xl = 2 * (L / 2 - CR - WIN)          # 152
yd = (W / 2 + 2) - (W / 2 - T - 2)   # 17
ycen = W / 2 - T / 2.0               # 88.5
frame = frame.cut(window(xl, yd, 0, -ycen))
frame = frame.cut(window(xl, yd, 0, ycen))

# left / right windows (short walls)
yl = 2 * (W / 2 - CR)                # 118
xcen = L / 2 - T / 2.0               # 114.5
frame = frame.cut(window(yd, yl, -xcen, 0))
frame = frame.cut(window(yd, yl, xcen, 0))

# ---------------- bag tuck slots in the top band ----------------
def slot(dx, dy, along_x=True):
    xlen, ylen = (SLOT_W, yd) if along_x else (yd, SLOT_W)
    return (cq.Workplane("XY")
            .box(xlen, ylen, SLOT_D + 4, centered=(True, True, True))
            .translate((dx, dy, H - SLOT_D / 2.0 + 2)))

for x in (-50.0, 0.0, 50.0):
    frame = frame.cut(slot(x, -ycen, True))
    frame = frame.cut(slot(x, ycen, True))
for y in (-25.0, 25.0):
    frame = frame.cut(slot(-xcen, y, False))
    frame = frame.cut(slot(xcen, y, False))

result = frame