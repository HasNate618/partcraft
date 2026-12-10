import cadquery as cq
from cadquery import Vector

# ---- overall envelope (mm) ----
W, D, H = 150.0, 90.0, 32.0      # block width, depth, height
HOLE_DEPTH = 26.0                # blind hole depth (leaves 6 mm floor)
LEAD = 2.0                       # countersink lead-in depth
LEAD_WIDEN = 2.0                 # extra radius at the top of each hole

# ---- hole layout: (x, y, diameter) ----
holes = [
    (-54, -26,  6), (-27, -26, 10), (0, -26, 12), (27, -26, 10), (54, -26,  6),
    (-54,   0,  6), (-27,   0,  8), (0,   0,  8), (27,   0,  8), (54,   0,  6),
    (-54,  26,  6), (-27,  26, 10), (0,  26, 12), (27,  26, 10), (54,  26,  6),
]

# ---- base block with softened edges ----
base = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))
base = base.edges("|Z").fillet(10.0)          # rounded corners
base = base.faces(">Z").edges().fillet(3.0)   # soft top rim
base = base.faces("<Z").edges().chamfer(1.5)  # tiny bottom chamfer (no elephant foot)

# ---- hole cutters: straight shank + funnel lead-in ----
cutters = []
for x, y, dia in holes:
    r = dia / 2.0
    # straight bore, from the top face down
    cutters.append(
        cq.Solid.makeCylinder(r, HOLE_DEPTH + 1.0,
                              Vector(x, y, H - HOLE_DEPTH), Vector(0, 0, 1))
    )
    # conical lead-in: small radius low, wide at the top surface
    cutters.append(
        cq.Solid.makeCone(r, r + LEAD_WIDEN, LEAD,
                          Vector(x, y, H - LEAD), Vector(0, 0, 1))
    )

result = base.cut(cq.Workplane("XY").add(cutters))