import cadquery as cq

# ---------- dimensions (mm) ----------
CUP_R     = 36.0    # cup outer radius
WALL      = 3.0
CUP_H     = 100.0   # cup height
BASE_T    = 4.0
PLATE_X0  = 34.0    # back plate inner face (buried in cup wall)
PLATE_X1  = 39.0    # back plate outer face -> rests against bench side
PLATE_W   = 70.0    # back plate width (y)
PLATE_TOP = 130.0
BENCH_Z   = 110.0   # bench top level / underside of hook arm
ARM_W     = 50.0    # hook arm width (y)
ARM_T     = 6.0     # hook arm thickness
PAD_X     = 50.0    # end of flat contact pad (sits on bench top)
TIP_X     = 56.0    # arm tip

# ---------- cup ----------
outer = cq.Workplane("XY").circle(CUP_R).extrude(CUP_H)
cavity = (
    cq.Workplane("XY").workplane(offset=BASE_T)
    .circle(CUP_R - WALL).extrude(CUP_H)
)
cup = outer.cut(cavity)
# soften the rim
cup = cup.faces(">Z").edges().chamfer(1.0)

# ---------- back plate (spine against bench side) ----------
plate = (
    cq.Workplane("XZ")
    .polyline([(PLATE_X0, 0), (PLATE_X1, 0), (PLATE_X1, PLATE_TOP), (PLATE_X0, PLATE_TOP)])
    .close()
    .extrude(PLATE_W / 2.0, both=True)
)

# ---------- hook arm over the bench top ----------
# flat pad contacting the bench top, then a 45 deg self-supporting ramp
arm = (
    cq.Workplane("XZ")
    .polyline([
        (PLATE_X1, BENCH_Z),
        (PAD_X, BENCH_Z),
        (TIP_X, BENCH_Z + ARM_T),
        (PLATE_X1, BENCH_Z + ARM_T),
    ])
    .close()
    .extrude(ARM_W / 2.0, both=True)
)

part = cup.union(plate).union(arm)

# ---------- soften outer edges ----------
part = part.edges(
    cq.selectors.NearestToPointSelector((PLATE_X1, PLATE_W / 2.0, PLATE_TOP))
).fillet(4.0)
part = part.edges(
    cq.selectors.NearestToPointSelector((PLATE_X1, -PLATE_W / 2.0, PLATE_TOP))
).fillet(4.0)

# gusset fillet where the hook arm meets the back plate (strengthens arm root)
part = part.edges(cq.selectors.NearestToPointSelector((PLATE_X1, 0.0, BENCH_Z + ARM_T))).fillet(6.0)

result = part.clean()