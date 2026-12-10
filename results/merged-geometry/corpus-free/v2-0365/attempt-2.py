import cadquery as cq

H = 110.0
OR = 37.5            # outer radius (dia 75)
WALL = 3.0
IR = OR - WALL       # 34.5
BASE = 4.0
FLAT_OUT = 35.5      # outer label flat plane, distance from axis (24 mm wide facet)
FLAT_IN = FLAT_OUT - WALL   # 32.5 -> inner flat keeps 3 mm wall
NOTCH_W = 30.0
NOTCH_H = 20.0

# ---- outer body
body = cq.Workplane("XY").circle(OR).extrude(H)

# ---- inner cavity: cylinder, flattened at the back so label wall stays 3 mm
cavity = cq.Workplane("XY").workplane(offset=BASE).circle(IR).extrude(H)
flat_slab = (cq.Workplane("XY")
             .workplane(offset=BASE)
             .center(0, FLAT_IN + 15.0)
             .box(60, 30, H + 10, centered=(True, True, False)))
cavity = cavity.cut(flat_slab)

cup = body.cut(cavity)

# ---- soften outer bottom edge
cup = cup.edges(cq.selectors.NearestToPointSelector((OR, 0, 0))).fillet(1.5)

# ---- label flat on the back (+Y)
flat_cut = (cq.Workplane("XY")
            .center(0, FLAT_OUT + 12.0)
            .box(80, 24, 2 * H, centered=(True, True, True)))
cup = cup.cut(flat_cut)

# ---- brush notch in the front rim (-Y): 30 wide x 20 tall
notch = (cq.Workplane("XY")
         .box(NOTCH_W, 13.0, 25.0, centered=(True, True, False))
         .translate((0, -36.0, H - NOTCH_H)))
cup = cup.cut(notch)

result = cup