import cadquery as cq

# ---- parameters (mm) ----
H_TOTAL   = 150.0   # overall height
BASE_D    = 120.0   # base depth (front-to-back)
BASE_T    = 20.0    # base slab thickness (weighted slab)
BASE_W    = 120.0   # base width

MEMB_W    = 8.0     # frame member width (jambs / head), in-plane
PLATE_T   = 8.0     # frame plate thickness, out-of-plane

OPEN_W    = 90.0    # arched opening width
OPEN_H    = 110.0   # arched opening height (from base top to crown)
OPEN_R    = OPEN_W / 2.0
LEG_H     = OPEN_H - OPEN_R          # straight leg height of the opening

FRAME_W   = OPEN_W + 2 * MEMB_W      # 106
FRAME_H   = H_TOTAL - BASE_T         # 130 (frame stands on the base slab)

FILLET_R  = 6.0

# ---- base slab ----
base = (
    cq.Workplane("XY")
    .box(BASE_W, BASE_D, BASE_T, centered=(True, False, False))
)

# ---- door-frame plate at the rear of the base ----
outer = (
    cq.Workplane("XY")
    .box(FRAME_W, PLATE_T, FRAME_H, centered=(True, False, False))
    .translate((0, 0, BASE_T))
)

# rectangular part of the opening (base top up to the springline)
cut_rect = (
    cq.Workplane("XY")
    .box(OPEN_W, PLATE_T + 2, LEG_H, centered=(True, True, False))
    .translate((0, PLATE_T / 2, BASE_T))
)

# semicircular arch capping the legs
cut_arch = cq.Workplane(obj=cq.Solid.makeCylinder(
    OPEN_R, PLATE_T + 2,
    cq.Vector(0, -1, BASE_T + LEG_H),
    cq.Vector(0, 1, 0)))

frame = outer.cut(cut_rect).cut(cut_arch)

part = base.union(frame)

# strength / print fillet where the frame plate meets the base slab
part = (
    part.edges(cq.selectors.BoxSelector(
        (-BASE_W, PLATE_T - 0.5, BASE_T - 0.5),
        ( BASE_W, PLATE_T + 0.5, BASE_T + 0.5)))
    .fillet(FILLET_R)
)

result = part