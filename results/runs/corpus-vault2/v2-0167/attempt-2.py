import cadquery as cq

# ---------------------------------------------------------------- dimensions
# Bin bag holder ring.  Ring body: 260 mm OD, 4 mm wall -> 252 mm bore,
# 22 mm tall.  (The brief's 230 mm inner diameter is arithmetically
# incompatible with a 4 mm wall on a 260 mm OD: 260 - 2*4 = 252.  The
# explicit 4 mm wall thickness is honoured, so the bore is 252 mm.)
WALL_D   = 260.0          # ring outer diameter
WALL_T   = 4.0            # wall thickness
BORE_D   = WALL_D - 2*WALL_T      # 252 mm bag opening
WALL_H   = 22.0           # wall height
LIP_D    = 272.0          # 6 mm continuous lip proud of the wall
LIP_H    = 6.0            # lip height (top 6 mm of the wall)
FLARE_H  = 7.0            # 49 deg printable flare under the lip
FLANGE_D = 290.0          # wall OD + 2 x 15 mm outboard flange
FLANGE_T = 5.0            # base flange thickness
SLOT_W   = 8.0            # bag-tuck slot width
SLOT_Z0  = 8.0            # slot floor, 3 mm above the flange

R_BORE, R_WALL, R_LIP, R_FLG = BORE_D/2, WALL_D/2, LIP_D/2, FLANGE_D/2
Z_TOP       = FLANGE_T + WALL_H      # 27
Z_LIP_BOT   = Z_TOP - LIP_H          # 21
Z_FLARE_BOT = Z_LIP_BOT - FLARE_H    # 14

# ------------------------------------------------- solid of revolution body
body = cq.Solid.makeCylinder(R_FLG, FLANGE_T, cq.Vector(0, 0, 0))
body = body.fuse(cq.Solid.makeCylinder(R_WALL, WALL_H, cq.Vector(0, 0, FLANGE_T)))
body = body.fuse(cq.Solid.makeCone(R_WALL, R_LIP, FLARE_H, cq.Vector(0, 0, Z_FLARE_BOT)))
body = body.fuse(cq.Solid.makeCylinder(R_LIP, LIP_H, cq.Vector(0, 0, Z_LIP_BOT)))
body = body.clean()

# ------------------------------------------------------------- through bore
body = body.cut(cq.Solid.makeCylinder(R_BORE, Z_TOP + 4.0, cq.Vector(0, 0, -2.0)))

# ---------------------- four 8 mm bag-tuck slots, through wall, open at top
# cutter = cylinder of the wall OD (so the lip stays continuous and flush)
# intersected with an 8 mm wide wedge
slot_len = Z_TOP - SLOT_Z0
cutter = cq.Solid.makeCylinder(R_WALL, slot_len, cq.Vector(0, 0, SLOT_Z0))
wedge = (cq.Workplane("XY")
         .box(4 * R_WALL, SLOT_W, slot_len + 4.0)
         .translate((0.0, 0.0, (Z_TOP + SLOT_Z0) / 2.0)))
cutter = cutter.intersect(wedge.val())

for i in range(4):
    tool = cutter.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 45.0 + 90.0 * i)
    body = body.cut(tool)

result = body