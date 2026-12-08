import cadquery as cq

# Corner bracket for a wooden shelf that slots into router-cut rebates.
# Assumed dimensions (mm):
#   legs 70 long x 40 wide x 8 thick
#   each leg carries a 5.6 wide x 3.6 tall tongue on its wood-facing side,
#   sized to slide into a 6 mm wide x 4 mm deep rebate routed with a router
#   (0.2 mm side clearance per face).
#   Leg A tongue engages a rebate in the underside of the shelf board,
#   leg B tongue engages a rebate in the face of the side panel.
#   Two 4.5 mm countersunk screw holes per leg (9 mm head, 90 deg csk).

L  = 70.0   # leg length
W  = 40.0   # bracket width (bearing depth)
T  = 8.0    # plate thickness
TW = 5.6    # tongue width (fits 6 mm rebate)
TH = 3.6    # tongue height (fits 4 mm deep rebate)
CLR = 0.2   # clearance in rebate
HOLE_D = 4.5
CSK_D  = 9.0
CSK_DEPTH = (CSK_D - HOLE_D) / 2.0  # 90 deg countersink

# --- L body: leg A horizontal (shelf sits on top, z=0 face), leg B vertical
# (back face x=0 against the side panel) ---
legA = cq.Workplane("XY").box(L, W, T, centered=False).translate((0, 0, -T))
legB = cq.Workplane("XY").box(T, W, L, centered=False).translate((0, 0, -L))

# --- tongues (slight overlap into the legs so the union is robust) ---
tongueA = (cq.Workplane("XY")
           .box(TW, W, TH + 0.5, centered=False)
           .translate((CLR, 0, -0.5)))                      # on top of leg A
tongueB = (cq.Workplane("XY")
           .box(TH + 0.5, TW, L, centered=False)
           .translate((-TH, CLR, -L)))                      # on back of leg B

result = legA.union(legB).union(tongueA).union(tongueB)

# --- round the inner corner for strength ---
result = result.edges(
    cq.selectors.NearestToPointSelector((T, W / 2.0, -T))
).fillet(5.0)

# --- countersunk screw holes ---
cutters = []
for x in (30.0, 55.0):  # leg A: screws go up into the shelf board
    cutters.append(cq.Solid.makeCylinder(HOLE_D / 2, T + 2,
                                         cq.Vector(x, W / 2, -T - 1),
                                         cq.Vector(0, 0, 1)))
    cutters.append(cq.Solid.makeCone(CSK_D / 2, HOLE_D / 2, CSK_DEPTH,
                                     cq.Vector(x, W / 2, -T),
                                     cq.Vector(0, 0, 1)))
    cutters.append(cq.Solid.makeCylinder(CSK_D / 2, 0.6,
                                         cq.Vector(x, W / 2, -T - 0.6),
                                         cq.Vector(0, 0, 1)))
for z in (-25.0, -55.0):  # leg B: screws go back into the side panel
    cutters.append(cq.Solid.makeCylinder(HOLE_D / 2, T + 2,
                                         cq.Vector(-1, W / 2, z),
                                         cq.Vector(1, 0, 0)))
    cutters.append(cq.Solid.makeCone(CSK_D / 2, HOLE_D / 2, CSK_DEPTH,
                                     cq.Vector(T, W / 2, z),
                                     cq.Vector(-1, 0, 0)))
    cutters.append(cq.Solid.makeCylinder(CSK_D / 2, 0.6,
                                         cq.Vector(T + 0.6, W / 2, z),
                                         cq.Vector(-1, 0, 0)))

for c in cutters:
    result = result.cut(c)

print("valid:", result.val().isValid())
print("solids:", len(result.val().Solids()))
bb = result.val().BoundingBox()
print("bbox mm: X=%.2f Y=%.2f Z=%.2f" % (bb.xlen, bb.ylen, bb.zlen))
print("bbox min: (%.2f, %.2f, %.2f) max: (%.2f, %.2f, %.2f)"
      % (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax))