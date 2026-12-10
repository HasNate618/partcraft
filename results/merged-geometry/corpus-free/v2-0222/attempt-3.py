import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 240.0, 165.0, 110.0      # overall length, width, body rim height
T, FLOOR, CR = 3.0, 3.5, 16.0      # wall thk, floor thk, outer corner radius
HT = 8.0                           # handle / centre divider wall thickness
HRISE = 65.0                       # handle rise above rim
TOPZ = H + HRISE                   # 175
SLOT_R = 38.0                      # hand slot half-width (semicircular top)
SLOT_Z0 = 117.0                    # slot bottom
SLOT_Z1 = 126.0                    # slot springline

# ---------------- hollow body ----------------
body = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z").fillet(CR)
)

cav = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(L - 2 * T, W - 2 * T)
    .extrude(H - FLOOR + 2)
    .edges("|Z").fillet(CR - T)
    .faces("<Z").edges().fillet(4.0)
)
body = body.cut(cav)

# soften rim
body = body.faces(">Z").edges().fillet(1.0)

# ---------------- handle wall (centre divider, full width) ----------------
handle = cq.Workplane("XY").box(HT, W, TOPZ, centered=(True, True, False))
body = body.union(handle)

# round the top edges of the handle (long edges only)
body = body.faces(">Z").edges("|Y").fillet(2.5)

# ---------------- hand slot (self supporting arch) ----------------
slot = (
    cq.Workplane("YZ")
    .workplane(offset=-HT / 2 - 1.0)
    .moveTo(-SLOT_R, SLOT_Z0)
    .lineTo(SLOT_R, SLOT_Z0)
    .lineTo(SLOT_R, SLOT_Z1)
    .threePointArc((0, SLOT_Z1 + SLOT_R), (-SLOT_R, SLOT_Z1))
    .close()
    .extrude(HT + 2.0)
)
body = body.cut(slot)

# ---------------- compartment divider ----------------
div = cq.Workplane("XY").box(T, W - 2.0, H, centered=(True, True, False)).translate((60.0, 0, 0))
body = body.union(div)

# ---------------- floor drain holes ----------------
holes = []
# left bin (big)
for x in (-92.0, -64.0, -36.0):
    for y in (-48.0, 48.0):
        holes.append((x, y))
# right bins
for cx in (31.0, 89.0):
    for dx in (-17.0, 17.0):
        for y in (-45.0, 45.0):
            holes.append((cx + dx, y))

drill = (
    cq.Workplane("XY")
    .pushPoints(holes)
    .circle(4.0)
    .extrude(FLOOR + 2.0)
)
body = body.cut(drill)

result = body