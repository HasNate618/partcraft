import cadquery as cq

# ---------------- parameters (mm) ----------------
H        = 90.0          # overall height
OD       = 80.0          # outer diameter
R        = OD / 2.0      # 40
WALL     = 3.0
BASE     = 5.0           # base thickness
INNER_R  = R - WALL      # 37
BACK_FLAT_X   = -(R - WALL)       # outer flat back face  x = -37
INNER_FLAT_X  = -(R - 2.0*WALL)   # inner flat back face  x = -34  (3 mm back wall)
HOOK_D   = 6.0           # hook hole diameter
HOOK_Z   = H - 10.0      # 10 mm from the top -> z = 80
DRAIN_D  = 5.0

# helper: axis aligned slab that removes everything below x1 (or between x0..x1)
def slab(x0, x1):
    w = x1 - x0
    return (cq.Workplane("XY")
              .box(w, OD + 60.0, H + 30.0)
              .translate((x0 + w/2.0, 0.0, H/2.0)))

# ---------------- outer shell ----------------
body = cq.Workplane("XY").circle(R).extrude(H)
body = body.cut(slab(-80.0, BACK_FLAT_X))          # flat back face for hanging

# ---------------- inner cavity (3 mm walls, 5 mm base) ----------------
cavity = (cq.Workplane("XY")
            .workplane(offset=BASE)
            .circle(INNER_R)
            .extrude(H + 5.0))
cavity = cavity.cut(slab(-80.0, INNER_FLAT_X))     # flat inner back face

cup = body.cut(cavity)

# ---------------- hook hole through the back wall ----------------
hook = (cq.Workplane("YZ")
          .center(0.0, HOOK_Z)
          .circle(HOOK_D / 2.0)
          .extrude(-70.0))                          # runs along -X through back wall
cup = cup.cut(hook)

# ---------------- drain hole in the base ----------------
drain = (cq.Workplane("XY").circle(DRAIN_D / 2.0).extrude(BASE + 5.0))
cup = cup.cut(drain)

result = cup