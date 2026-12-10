import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 300.0, 200.0, 25.0     # outer length, width, height
FLOOR = 2.0                      # floor thickness
WALL = 2.0                       # wall thickness at the base
RIM = 10.0                       # flat rim width at the top
R_OUT = 15.0                     # outer corner fillet
TAPER_START = 8.0                # height where the wall starts thickening into the rim
TOP = H + 1.0                    # cavity overshoot above the top face
NOTCH_W = 40.0                   # finger notch width (along Y)
NOTCH_Z = 13.0                   # notch floor height -> 12 mm deep notch
LIP = 1.5                        # rounded lip radius
K = 0.70710678


def inner_dims(z):
    """interior size / corner radius at height z (wall 2 mm -> rim 10 mm)"""
    tw = WALL if z <= TAPER_START else WALL + (RIM - WALL) * (z - TAPER_START) / (H - TAPER_START)
    return (L - 2.0 * tw, W - 2.0 * tw, R_OUT - tw)


def rrect(wp, w, d, r):
    """closed rounded-rectangle wire (lines + true quarter arcs)"""
    hw, hd, k = w / 2.0, d / 2.0, r * K
    wp = wp.moveTo(-hw + r, -hd).lineTo(hw - r, -hd)
    wp = wp.threePointArc((hw - r + k, -hd + r - k), (hw, -hd + r)).lineTo(hw, hd - r)
    wp = wp.threePointArc((hw - r + k, hd - r + k), (hw - r, hd)).lineTo(-hw + r, hd)
    wp = wp.threePointArc((-hw + r - k, hd - r + k), (-hw, hd - r)).lineTo(-hw, -hd + r)
    wp = wp.threePointArc((-hw + r - k, -hd + r - k), (-hw + r, -hd))
    return wp.close()


# ---------------- outer body ----------------
outer = cq.Workplane("XY").box(L, W, H, centered=(True, True, False)).edges("|Z").fillet(R_OUT)

# ---------------- cavity ----------------
w0, d0, r0 = inner_dims(FLOOR)
w1, d1, r1 = inner_dims(TAPER_START)
w2, d2, r2 = inner_dims(TOP)

# straight 2 mm wall section
lower = rrect(cq.Workplane("XY"), w0, d0, r0).extrude(TAPER_START - FLOOR).translate((0, 0, FLOOR))

# tapered section : 2 mm wall blending up to the 10 mm rim
upper = (
    rrect(cq.Workplane("XY"), w1, d1, r1)
    .workplane(offset=TOP - TAPER_START)
    .union(rrect(cq.Workplane("XY"), w2, d2, r2).translate((0, 0, TOP - TAPER_START)))
)
upper = (
    rrect(cq.Workplane("XY"), w1, d1, r1)
    .workplane(offset=TOP - TAPER_START)
    .loft(ruled=True)
)
# rebuild loft properly on two stacked wires
u1 = rrect(cq.Workplane("XY"), w1, d1, r1)
u2 = rrect(cq.Workplane("XY"), w2, d2, r2).translate((0, 0, TOP - TAPER_START))
upper = cq.Workplane("XY").add(u1.val()).add(u2.val()).loft(ruled=True).translate((0, 0, TAPER_START))

tray = outer.cut(lower).cut(upper)

# ---------------- 1.5 mm rounded lip ----------------
tray = tray.faces(">Z").edges().fillet(LIP)


# ---------------- finger notches on the short sides ----------------
def notch_cutter(sign):
    return (
        cq.Workplane("XY")
        .center(sign * 145.0, 0)
        .box(30.0, NOTCH_W, H + 2.0 - NOTCH_Z, centered=(True, True, False))
        .translate((0, 0, NOTCH_Z))
    )


tray = tray.cut(notch_cutter(1).union(notch_cutter(-1)))

result = tray