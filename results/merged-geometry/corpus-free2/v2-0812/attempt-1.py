import cadquery as cq

# --- Bolt collar ("top-hat" washer) for an M8 bolt ---------------------------
BORE_D   = 8.5    # clearance bore for M8 shank
FLANGE_D = 22.0   # wide bearing flange OD (stops the head pulling through)
FLANGE_T = 2.0    # flange thickness
BOSS_D   = 14.0   # hub OD
BOSS_H   = 8.0    # hub height (spacers the head off the surface)
FILLET_R = 1.0    # shoulder fillet
CHAMFER  = 0.6    # lead-in chamfer on the bore

TOTAL_H = FLANGE_T + BOSS_H

# flange disc + hub
part = (
    cq.Workplane("XY")
    .circle(FLANGE_D / 2)
    .extrude(FLANGE_T)
    .faces(">Z")
    .workplane()
    .circle(BOSS_D / 2)
    .extrude(BOSS_H)
)

# concave shoulder fillet (box selects only the junction circle)
part = part.edges(
    cq.selectors.BoxSelector(
        (-BOSS_D / 2 - 0.5, -BOSS_D / 2 - 0.5, FLANGE_T - 0.01),
        (BOSS_D / 2 + 0.5,  BOSS_D / 2 + 0.5,  FLANGE_T + 0.01),
    )
).fillet(FILLET_R)

# through bore
part = part.faces(">Z").workplane().hole(BORE_D)

# lead-in chamfers on both bore ends
half = BORE_D / 2 + 0.25
part = part.edges(
    cq.selectors.BoxSelector((-half, -half, TOTAL_H - 0.01), (half, half, TOTAL_H + 0.01))
).chamfer(CHAMFER)
part = part.edges(
    cq.selectors.BoxSelector((-half, -half, -0.01), (half, half, 0.01))
).chamfer(CHAMFER)

# small edge break on the flange rim and hub top for handling/printing
part = part.faces(">Z").edges(
    cq.selectors.BoxSelector((-BOSS_D, -BOSS_D, TOTAL_H - 0.01), (BOSS_D, BOSS_D, TOTAL_H + 0.01))
).chamfer(0.5)

result = part