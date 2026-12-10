import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 240.0, 200.0, 105.0     # overall width (X), depth (Y), height (Z)
T = 12.0                          # top plate thickness
R = 12.0                          # plan-view corner radius

LEG_TOP = 20.0                    # leg thickness at top
LEG_BOT = 36.0                    # leg thickness at base (flared for stability)

POCKET_W, POCKET_D = 190.0, 140.0 # shallow catch-all tray on top
POCKET_R, POCKET_Z = 8.0, 3.0

SLOT_W, SLOT_D, SLOT_Y = 36.0, 12.0, 80.0   # cable pass-through slot

BACK_T, BACK_H = 12.0, 53.0       # rear brace panel
FOOT_D, FOOT_Z = 20.0, 2.0        # rubber-foot recesses

# ---------------- top plate ----------------
plate = (
    cq.Workplane("XY")
    .rect(W, D)
    .vertices().fillet(R)
    .extrude(T)
    .faces(">Z").edges().fillet(2.0)
    .translate((0, 0, H - T))
)

# ---------------- plan profile prism (shared by plate + legs) ----------------
prism = (
    cq.Workplane("XY")
    .rect(W, D)
    .vertices().fillet(R)
    .extrude(H)
)

# ---------------- one leg (flared, full depth) ----------------
trap = (
    cq.Workplane("XZ")
    .polyline([(W / 2, 0.0), (W / 2 - LEG_BOT, 0.0),
               (W / 2 - LEG_TOP, H - T), (W / 2, H - T)])
    .close()
    .extrude(D / 2, both=True)
)
leg_r = trap.intersect(prism)
leg_l = leg_r.mirror("YZ")

# ---------------- rear brace panel ----------------
back = (
    cq.Workplane("XY")
    .box(W - 2 * LEG_TOP, BACK_T, BACK_H, centered=(True, False, False))
    .translate((0, D / 2 - BACK_T, H - T - BACK_H))
)

# ---------------- foot recesses ----------------
feet = (
    cq.Workplane("XY")
    .pushPoints([(102, 80), (102, -80), (-102, 80), (-102, -80)])
    .circle(FOOT_D / 2)
    .extrude(FOOT_Z)
)

# ---------------- tray pocket ----------------
pocket = (
    cq.Workplane("XY")
    .rect(POCKET_W, POCKET_D)
    .vertices().fillet(POCKET_R)
    .extrude(POCKET_Z)
    .translate((0, 0, H - POCKET_Z))
)

# ---------------- cable slot ----------------
slot = (
    cq.Workplane("XY")
    .rect(SLOT_W, SLOT_D)
    .vertices().fillet(SLOT_D / 2)
    .extrude(T + 2)
    .translate((0, SLOT_Y, H - T - 1))
)

# ---------------- assemble ----------------
result = (
    plate.union(leg_r).union(leg_l).union(back)
    .cut(feet).cut(pocket).cut(slot)
    .clean()
)

print("volume mm^3:", result.val().Volume())