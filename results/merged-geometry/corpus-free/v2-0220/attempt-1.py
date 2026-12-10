import cadquery as cq

# ---- dimensions (mm) ----
H       = 65.0    # overall height
BOT     = 46.0    # outer footprint at the bottom
TOP     = 62.0    # outer width where the straight taper ends
LIP_TOP = 66.0    # outer width at the very top (flared rim)
LIP_Z   = 58.0    # height at which the rim flare begins
WALL    = 2.4     # side wall thickness
FLOOR   = 2.5     # bottom thickness

taper   = (TOP - BOT) / 2.0 / H                 # half-width growth per mm of height
w_mid   = BOT + 2.0 * taper * LIP_Z             # outer width at LIP_Z
wi_bot  = BOT - 2.0 * WALL + 2.0 * taper * FLOOR
wi_top  = BOT - 2.0 * WALL + 2.0 * taper * (H + 5.0)

# ---- outer shell: bottom -> shoulder -> flared rim ----
outer = (
    cq.Workplane("XY")
    .rect(BOT, BOT).vertices().fillet(6.0)
    .workplane(offset=LIP_Z)
    .rect(w_mid, w_mid).vertices().fillet(9.7)
    .workplane(offset=H - LIP_Z)
    .rect(LIP_TOP, LIP_TOP).vertices().fillet(10.5)
    .loft(ruled=True)
    .edges(">Z").fillet(1.0)      # softened rim top
    .edges("<Z").chamfer(0.8)     # bottom chamfer (clean first layer)
)

# ---- inner cavity (same taper, uniform wall, ends above the rim) ----
inner = (
    cq.Workplane("XY").workplane(offset=FLOOR)
    .rect(wi_bot, wi_bot).vertices().fillet(3.5)
    .workplane(offset=H + 5.0 - FLOOR)
    .rect(wi_top, wi_top).vertices().fillet(7.5)
    .loft(ruled=True)
)

pot = outer.cut(inner)

# ---- drainage: four corner holes + one central hole ----
drains = (
    cq.Workplane("XY").workplane(offset=-1.0)
    .pushPoints([(11, 11), (-11, 11), (11, -11), (-11, -11)]).circle(2.5)
    .extrude(FLOOR + 2.0)
    .union(
        cq.Workplane("XY").workplane(offset=-1.0).circle(3.5).extrude(FLOOR + 2.0)
    )
)

pot = pot.cut(drains)

result = pot