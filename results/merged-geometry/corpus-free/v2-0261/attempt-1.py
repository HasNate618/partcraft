import cadquery as cq

# ---- parameters (mm) ----
L, W, H = 300.0, 200.0, 25.0     # outer length, width, height
FLOOR = 2.0                      # floor thickness
WALL = 2.0                       # wall thickness at the base
RIM = 10.0                       # flat rim width at the top
R_OUT = 15.0                     # outer corner fillet
TAPER_START = 8.0                # height where wall starts thickening into rim
TOP = H + 1.0                    # cavity overshoot above the top face

NOTCH_W = 40.0                   # finger notch width (along Y)
NOTCH_Z = 13.0                   # notch floor height  -> 12 mm deep
LIP = 1.5                        # rounded lip radius


def inner_dims(z):
    """interior half-widths / corner radius at height z"""
    tw = WALL if z <= TAPER_START else WALL + (RIM - WALL) * (z - TAPER_START) / (H - TAPER_START)
    return (L - 2.0 * tw, W - 2.0 * tw, R_OUT - tw)


# ---- outer body ----
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R_OUT)
)

# ---- cavity: straight base section + tapered section up to the rim ----
w0, d0, r0 = inner_dims(FLOOR)
w1, d1, r1 = inner_dims(TAPER_START)
w2, d2, r2 = inner_dims(TOP)

lower = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(w0, d0).vertices().fillet(r0)
    .extrude(TAPER_START - FLOOR)
)

upper = (
    cq.Workplane("XY")
    .workplane(offset=TAPER_START)
    .rect(w1, d1).vertices().fillet(r1)
    .workplane(offset=TOP - TAPER_START)
    .rect(w2, d2).vertices().fillet(r2)
    .loft(ruled=True)
)

cavity = lower.union(upper)

tray = outer.cut(cavity)

# ---- 1.5 mm rounded lip on the top outer edge and on the rim's inner edge ----
tray = tray.faces(">Z").edges().fillet(LIP)

# ---- finger notches on both short sides (200 mm ends) ----
def notch_cutter(sign):
    return (
        cq.Workplane("XY")
        .workplane(offset=NOTCH_Z)
        .center(sign * 145.0, 0)
        .box(30.0, NOTCH_W, H + 2.0 - NOTCH_Z, centered=(True, True, False))
    )

cutters = notch_cutter(1).union(notch_cutter(-1))
tray = tray.cut(cutters)

result = tray