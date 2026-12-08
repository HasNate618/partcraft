import cadquery as cq

# ---------------- Monitor riser for a 27" display (all mm) ----------------
# Shelf 520 x 240 x 18, top surface 105 mm above the desk.
# Four 30 mm square legs, outer faces inset 20 mm from each shelf corner.
# Front corners rounded R25 in plan ("25 mm rounded front edge").
# Cable trough 480 x 70 cut into the top, open through the rear edge;
# a 6 mm floor is left so the rear legs (which sit under the trough)
# stay attached to the shelf.
# A 3 mm recess in the shelf underside between the legs gives 90 mm
# clear knee space under the middle for a keyboard.

W, D, T = 520.0, 240.0, 18.0
H = 105.0
LEG, INSET = 30.0, 20.0
LEG_H = H - T            # 87 mm
FRONT_R = 25.0
TROUGH_W, TROUGH_D, TROUGH_CUT = 480.0, 70.0, 12.0   # 12 deep -> 6 mm floor
KNEE_CLEAR = 90.0
RECESS = KNEE_CLEAR - LEG_H   # 3 mm underside recess

# ---- Shelf with rounded front corners ----
shelf = (
    cq.Workplane("XY")
    .box(W, D, T, centered=(False, False, False))
    .translate((0, 0, LEG_H))
    .edges("|Z and <Y")
    .fillet(FRONT_R)
)

# ---- Cable trough: 480 x 70, open at the rear edge ----
trough = (
    cq.Workplane("XY")
    .box(TROUGH_W, TROUGH_D + 5, TROUGH_CUT, centered=(False, False, False))
    .translate(((W - TROUGH_W) / 2, D - TROUGH_D, H - TROUGH_CUT))
)
shelf = shelf.cut(trough)

# ---- Underside recess for 90 mm knee clearance between the legs ----
recess = (
    cq.Workplane("XY")
    .box(W - 2 * (INSET + LEG), D - TROUGH_D, RECESS + 1, centered=(False, False, False))
    .translate((INSET + LEG, 0, LEG_H - 1))
)
shelf = shelf.cut(recess)

# ---- Four 30 mm square legs, inset 20 mm from each corner ----
result = shelf
for x in (INSET, W - INSET - LEG):
    for y in (INSET, D - INSET - LEG):
        leg = (
            cq.Workplane("XY")
            .box(LEG, LEG, LEG_H + 1, centered=(False, False, False))
            .translate((x, y, 0))
        )
        result = result.union(leg)

print("valid:", result.val().isValid())
print("solids:", len(result.solids().vals()))
bb = result.val().BoundingBox()
print("bbox:", round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2))