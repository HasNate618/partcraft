import cadquery as cq

# ---------------- parameters (mm) ----------------
L = 400.0          # length along the rail (X)
W = 100.0          # planter body width (Y)
H = 90.0           # planter body height / depth (Z)
T_WALL = 3.0       # wall thickness
T_FLOOR = 4.0      # floor thickness

HOOK_DROP = 60.0   # how far the hook legs hang down
RAIL = 40.0        # rail size to grip
CLEAR = 1.0        # clearance per side
CH_W = RAIL + 2 * CLEAR         # 42  -> channel opening width
CH_TOP = H - T_WALL             # 87  -> ceiling of the channel
LEG_BOT = H - HOOK_DROP         # 30  -> bottom edge of the hook legs

Y_BACK = -W / 2.0               # -50 -> outer face of the back wall
Y_CH_OUT = Y_BACK - CH_W        # -92 -> far side of the channel
Y_HOOK_OUT = Y_CH_OUT - T_WALL  # -95 -> outside face of the hook wall

# ---------------- planter body (solid) ----------------
body = cq.Solid.makeBox(L, W, H, cq.Vector(-L / 2.0, -W / 2.0, 0.0))

# ---------------- hook block: outer leg + top bridge ----------------
hy0 = Y_HOOK_OUT
hy1 = Y_BACK + T_WALL + 2.0     # overlap into the back wall for a clean fuse
hook = cq.Solid.makeBox(L, hy1 - hy0, H - LEG_BOT,
                        cq.Vector(-L / 2.0, hy0, LEG_BOT))
part = body.fuse(hook)

# ---------------- downward-opening hook channel ----------------
chan = cq.Solid.makeBox(L + 20.0, CH_W, CH_TOP - (LEG_BOT - 5.0),
                        cq.Vector(-(L + 20.0) / 2.0, Y_CH_OUT, LEG_BOT - 5.0))
part = part.cut(chan)

# ---------------- soil cavity (open top) ----------------
cav = cq.Solid.makeBox(L - 2 * T_WALL, W - 2 * T_WALL, H,
                       cq.Vector(-(L - 2 * T_WALL) / 2.0,
                                 -(W - 2 * T_WALL) / 2.0, T_FLOOR))
part = part.cut(cav)

# ---------------- four 6 mm drain holes in the floor ----------------
for x in (-150.0, -50.0, 50.0, 150.0):
    drill = cq.Solid.makeCylinder(3.0, T_FLOOR + 2.0,
                                  cq.Vector(x, 0.0, -1.0),
                                  cq.Vector(0, 0, 1))
    part = part.cut(drill)

result = part