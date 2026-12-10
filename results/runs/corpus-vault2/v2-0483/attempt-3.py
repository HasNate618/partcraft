import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 240.0, 200.0, 105.0     # overall width (X), depth (Y), height (Z)
T = 12.0                          # top plate thickness
R = 12.0                          # plan-view corner radius

LEG_TOP, LEG_BOT = 20.0, 36.0     # leg thickness at top / at base (flared)

POCKET_W, POCKET_D, POCKET_R, POCKET_Z = 190.0, 140.0, 8.0, 3.0   # top tray
SLOT_W, SLOT_D, SLOT_Y = 36.0, 12.0, 80.0                         # cable slot
BACK_T, BACK_H = 12.0, 53.0       # rear brace panel
FOOT_D, FOOT_Z = 20.0, 2.0        # rubber-foot recesses


def rbox(w, d, h, r, loc=(0.0, 0.0, 0.0)):
    """Box with rounded vertical edges, centred on XY, located at loc (its centre)."""
    b = cq.Workplane("XY").box(w, d, h)
    if r > 0:
        b = b.edges("|Z").fillet(r)
    return b.translate(loc)


# ---------------- top plate ----------------
plate = rbox(W, D, T, R, (0, 0, H - T / 2))
plate = plate.faces(">Z").edges().fillet(2.0)

# ---------------- shared plan prism ----------------
prism = rbox(W, D, H, R, (0, 0, H / 2))

# ---------------- legs (flared, full depth) ----------------
leg_r = (
    cq.Workplane("XZ")
    .polyline([(W / 2, H - T), (W / 2 - LEG_TOP, H - T),
               (W / 2 - LEG_BOT, 0.0), (W / 2, 0.0)])
    .close()
    .extrude(D / 2, both=True)
    .intersect(prism)
)
leg_l = (
    cq.Workplane("XZ")
    .polyline([(-W / 2, 0.0), (-(W / 2 - LEG_BOT), 0.0),
               (-(W / 2 - LEG_TOP), H - T), (-W / 2, H - T)])
    .close()
    .extrude(D / 2, both=True)
    .intersect(prism)
)

# ---------------- rear brace panel ----------------
back = (
    cq.Workplane("XY")
    .box(W - 2 * LEG_TOP, BACK_T, BACK_H)
    .translate((0, D / 2 - BACK_T / 2, H - T - BACK_H / 2))
)

# ---------------- assembly ----------------
riser = plate.union(leg_r).union(leg_l).union(back)

# foot recesses
feet = (
    cq.Workplane("XY")
    .pushPoints([(102, 80), (102, -80), (-102, 80), (-102, -80)])
    .circle(FOOT_D / 2)
    .extrude(FOOT_Z)
)
riser = riser.cut(feet)

# shallow catch-all tray in the top face
riser = riser.cut(rbox(POCKET_W, POCKET_D, 10.0, POCKET_R, (0, 0, H + 2)))

# cable pass-through slot
riser = riser.cut(rbox(SLOT_W, SLOT_D, T + 4, SLOT_D / 2 - 0.5, (0, SLOT_Y, H - T / 2)))

result = riser.clean()

bb = result.val().BoundingBox()
print("bbox", bb.xlen, bb.ylen, bb.zlen, "volume", result.val().Volume())