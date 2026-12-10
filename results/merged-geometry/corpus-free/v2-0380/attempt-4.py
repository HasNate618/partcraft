import cadquery as cq
from cadquery import Vector

# ---------- dimensions (mm) ----------
TOP_D      = 90.0            # round top outer diameter
TOP_R      = TOP_D / 2.0     # 45
CONE_H     = 80.0            # taper height
SPOUT_D    = 12.0            # spout outer diameter
SPOUT_R    = SPOUT_D / 2.0   # 6
SPOUT_L    = 40.0            # spout length
WALL       = 2.5             # wall thickness
BASE_W     = 50.0            # square base flange side
BASE_T     = 3.0             # base flange thickness

Z_CONE_BOT = SPOUT_L         # 40  (cone sits on top of the spout)
Z_TOP      = SPOUT_L + CONE_H  # 120

IN_R_TOP   = TOP_R - WALL      # 42.5  inner radius at the rim
IN_R_SPOUT = SPOUT_R - WALL    # 3.5   bore radius (7 mm through hole)

# ---------- outer body ----------
base  = cq.Solid.makeBox(BASE_W, BASE_W, BASE_T,
                         Vector(-BASE_W / 2.0, -BASE_W / 2.0, 0.0))
spout = cq.Solid.makeCylinder(SPOUT_R, SPOUT_L, Vector(0, 0, 0), Vector(0, 0, 1))
cone  = cq.Solid.makeCone(SPOUT_R, TOP_R, CONE_H, Vector(0, 0, Z_CONE_BOT), Vector(0, 0, 1))
body  = base.fuse(spout).fuse(cone).clean()

# ---------- hollow cavity ----------
in_cone = cq.Solid.makeCone(IN_R_SPOUT, IN_R_TOP, CONE_H,
                            Vector(0, 0, Z_CONE_BOT), Vector(0, 0, 1))
in_bore = cq.Solid.makeCylinder(IN_R_SPOUT, SPOUT_L + 2.0,
                                Vector(0, 0, -1.0), Vector(0, 0, 1))
in_top  = cq.Solid.makeCylinder(IN_R_TOP, 5.0,
                                Vector(0, 0, Z_TOP), Vector(0, 0, 1))
cavity  = in_cone.fuse(in_bore).fuse(in_top).clean()

hollow = body.cut(cavity).clean()
solids = hollow.Solids()
result = solids[0] if len(solids) == 1 else hollow