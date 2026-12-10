import cadquery as cq

# ---- dimensions (mm) ----
L, W, H = 150.0, 70.0, 90.0   # outer footprint and height
WALL   = 3.0                  # side wall thickness
BASE   = 4.0                  # base thickness
LIP    = 12.0                 # drainage lip width around top rim
LIP_H  = 12.0                 # lip height (45 deg under-slope)
DRAIN_D = 6.0                 # drain hole diameter

# ---- main tub body ----
body = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))

# ---- flared drainage lip around the top rim (45 deg underside) ----
flange = (
    cq.Workplane("XY")
    .workplane(offset=H - LIP_H)
    .rect(L, W)
    .workplane(offset=LIP_H)
    .rect(L + 2 * LIP, W + 2 * LIP)
    .loft()
)
part = body.union(flange)

# ---- hollow the tub (leaves 3 mm walls, 4 mm base) ----
cavity = (
    cq.Workplane("XY")
    .workplane(offset=BASE)
    .rect(L - 2 * WALL, W - 2 * WALL)
    .extrude(H)          # overshoots the top so the tub is open
)
part = part.cut(cavity)

# ---- central drain hole through the base ----
drain = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .circle(DRAIN_D / 2.0)
    .extrude(BASE + 2.0)
)
part = part.cut(drain)

# ---- soften the inner top rim edge only (keeps the 12 mm lip full size) ----
inner_rim = cq.selectors.BoxSelector((-72.5, -32.5, H - 1.0), (72.5, 32.5, H + 1.0))
part = part.edges(inner_rim).fillet(2.0)

result = part