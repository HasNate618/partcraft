import cadquery as cq

# --- Pegboard hook set: 4 hooks on one common spine strip ---
# Standard pegboard: 6.35 mm holes on a 25.4 mm grid, board ~4.8 mm thick.
PEG_D   = 5.8    # peg diameter (clearance fit in 6.35 mm holes)
PEG_LEN = 8.0    # peg shaft length
TIP_L   = 1.5    # conical lead-in tip length
THICK   = 6.0    # hook thickness = print height (flat on bed)
SPINE_T = 4.0    # spine thickness (X)
SPINE_H = 24.0   # spine height per hook zone
N       = 4      # number of hooks
PITCH   = 25.4   # hole-to-hole spacing so hooks fit adjacent holes
ARM_L   = 32.0   # arm reach from wall face
ARM_T   = 4.0    # arm thickness (Y)
LIP_T   = 4.0    # lip thickness (X)
LIP_H   = 14.0   # retaining lip height
PEG_Y   = 18.0   # peg centre above arm underside (hangs near top)

total_y = (N - 1) * PITCH + SPINE_H

# Back spine strip lying on the print bed
result = cq.Workplane("XY").box(SPINE_T, total_y, THICK, centered=False)

for i in range(N):
    yc = i * PITCH
    # horizontal arm carrying the tools
    result = result.union(
        cq.Workplane("XY").box(ARM_L - SPINE_T, ARM_T, THICK, centered=False)
        .translate((SPINE_T, yc, 0)))
    # upturned retaining lip at the arm end
    result = result.union(
        cq.Workplane("XY").box(LIP_T, LIP_H, THICK, centered=False)
        .translate((ARM_L - LIP_T, yc, 0)))
    # peg that goes into the pegboard hole, with conical lead-in tip
    peg = cq.Solid.makeCylinder(PEG_D / 2.0, PEG_LEN,
                                cq.Vector(0, yc + PEG_Y, THICK / 2.0),
                                cq.Vector(-1, 0, 0))
    tip = cq.Solid.makeCone(PEG_D / 2.0, 1.8, TIP_L,
                            cq.Vector(-PEG_LEN, yc + PEG_Y, THICK / 2.0),
                            cq.Vector(-1, 0, 0))
    result = result.union(cq.Workplane().add(peg)).union(cq.Workplane().add(tip))

# Round the stress-raising corners (vertical edges, selected by position)
def fillet_edge(wp, x, y, r):
    sel = cq.selectors.BoxSelector((x - 0.3, y - 0.3, -1.0),
                                   (x + 0.3, y + 0.3, THICK + 1.0))
    return wp.edges(sel).fillet(r)

for i in range(N):
    yc = i * PITCH
    fillets = [
        (SPINE_T, yc, 2.5),                # arm underside / spine
        (SPINE_T, yc + ARM_T, 2.5),        # arm top / spine
        (ARM_L - LIP_T, yc + ARM_T, 2.5),  # arm top / lip inside
        (ARM_L, yc + ARM_T, 2.0),          # arm tip / lip outside
        (ARM_L - LIP_T, yc + LIP_H, 1.5),  # lip top inside
        (ARM_L, yc + LIP_H, 1.5),          # lip top outside
    ]
    for x, y, r in fillets:
        result = fillet_edge(result, x, y, r)

# Soften the two free spine end corners
result = fillet_edge(result, 0.0, 0.0, 1.5)
result = fillet_edge(result, 0.0, total_y, 1.5)
result = fillet_edge(result, SPINE_T, total_y, 1.5)

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen)