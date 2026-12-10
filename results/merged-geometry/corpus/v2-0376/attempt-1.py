import cadquery as cq

# ---------- parameters (mm) ----------
OD = 80.0             # body outer diameter
WALL = 3.0            # wall thickness
HEIGHT = 90.0         # overall height
FLANGE_W = 5.0        # flange radial width beyond the body OD
FLANGE_DROP = 10.0    # flange top face distance below the top rim
FLANGE_RIM_H = 3.0    # flange vertical outer rim height
BASE_H = 20.0         # solid base height
HOLE_D = 10.0         # centre hole diameter

R_OUT = OD / 2.0                     # 40.0
R_IN = R_OUT - WALL                  # 37.0
R_FL = R_OUT + FLANGE_W              # 45.0
Z_FL_TOP = HEIGHT - FLANGE_DROP      # 80.0
Z_FL_RIM = Z_FL_TOP - FLANGE_RIM_H   # 77.0
Z_FL_ROOT = Z_FL_RIM - FLANGE_W      # 72.0  (45 deg self-supporting gusset)

# ---- body shell: solid cylinder, cavity cut, base left 20 mm thick ----
body = cq.Workplane("XY").circle(R_OUT).extrude(HEIGHT)
body = body.cut(
    cq.Workplane("XY").workplane(offset=BASE_H).circle(R_IN).extrude(HEIGHT - BASE_H + 1.0)
)

# ---- centre hole through the 20 mm base ----
body = body.cut(cq.Workplane("XY").circle(HOLE_D / 2.0).extrude(BASE_H + 1.0))

# ---- flange: 45 deg conical gusset + vertical outer rim ----
gusset = cq.Solid.makeCone(R_OUT, R_FL, FLANGE_RIM_H, cq.Vector(0, 0, Z_FL_ROOT), cq.Vector(0, 0, 1))
rim = cq.Workplane("XY").workplane(offset=Z_FL_RIM).circle(R_FL).extrude(FLANGE_RIM_H)
body = body.union(gusset).union(rim)

# ---- small chamfer on the bottom outer edge (print-friendly) ----
body = body.edges(cq.selectors.NearestToPointSelector((R_OUT, 0.0, 0.0))).chamfer(1.0)

result = body