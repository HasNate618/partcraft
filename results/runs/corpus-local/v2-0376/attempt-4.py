import cadquery as cq

# ---- parameters (mm) ----
OD        = 80.0   # outer diameter of the main barrel
H         = 90.0   # overall height
WALL      = 3.0    # wall thickness
FLANGE_W  = 5.0    # radial width of the flange
FLANGE_TOP_FROM_TOP = 10.0   # flange top face sits 10 mm below the part top
FLANGE_T  = 5.0    # flange thickness
BASE_T    = 20.0   # solid base thickness
HOLE_D    = 10.0   # centre drain hole diameter

R_OUT   = OD / 2.0                 # 40
R_IN    = OD / 2.0 - WALL          # 37
R_FL    = OD / 2.0 + FLANGE_W      # 45

# ---- main barrel + flange ----
barrel = cq.Workplane("XY").circle(R_OUT).extrude(H)

flange = (
    cq.Workplane("XY")
    .workplane(offset=H - FLANGE_TOP_FROM_TOP - FLANGE_T)
    .circle(R_FL)
    .extrude(FLANGE_T)
)

part = barrel.union(flange)

# ---- internal cavity (leaves a 20 mm solid base) ----
bore = (
    cq.Workplane("XY")
    .workplane(offset=BASE_T)
    .circle(R_IN)
    .extrude(H - BASE_T + 5.0)
)
part = part.cut(bore)

# ---- gentle fillet where the cup cavity meets the solid base ----
part = part.edges(
    cq.selectors.BoxSelector((-40, -40, BASE_T - 1), (40, 40, BASE_T + 1))
).fillet(3.0)

# ---- 10 mm centre hole through the base ----
drain = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .circle(HOLE_D / 2.0)
    .extrude(BASE_T + 4.0)
)
part = part.cut(drain)

# ---- top rim chamfer to guide a cup in ----
part = part.edges(">Z").chamfer(1.0)

result = part