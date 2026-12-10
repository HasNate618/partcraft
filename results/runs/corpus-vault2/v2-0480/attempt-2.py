import cadquery as cq

# ---------------- parameters (mm) ----------------
W       = 600.0   # overall width  (X)
D       = 260.0   # overall depth  (Y)
H       = 130.0   # overall height (Z)
TOP_T   = 8.0     # top plate thickness
LEG     = 40.0    # leg outer square section
WALL    = 8.0     # leg wall thickness
RAIL    = 20.0    # rail square section
FIL     = 4.0     # fillet radius
CABLE_D = 60.0    # cable hole diameter
CABLE_Y = 75.0    # cable hole centre (5 mm clear of the rear rail)

PLATE_Z0 = H - TOP_T              # underside of top plate  (122)
LEG_H    = H - TOP_T              # exposed leg height     (122)
LEG_CX   = W / 2.0 - LEG / 2.0    # 280
LEG_CY   = D / 2.0 - LEG / 2.0    # 110
RAIL_CY  = D / 2.0 - RAIL / 2.0   # 120 (rail flush with leg outer face)
EMBED    = 1.0                    # overlap for robust booleans
RAIL_EXT = 4.0                    # rail extension into each leg

# ---------------- top plate ----------------
top = (cq.Workplane("XY")
       .box(W, D, TOP_T, centered=(True, True, False))
       .translate((0, 0, PLATE_Z0)))
top = top.edges("|Z").fillet(FIL)          # 4 mm corner radii

# 60 mm cable hole at rear centre
hole = (cq.Workplane("XY")
        .circle(CABLE_D / 2.0)
        .extrude(TOP_T + 2.0)
        .translate((0, CABLE_Y, PLATE_Z0 - 1.0)))
top = top.cut(hole)
top = top.faces(">Z").edges().fillet(FIL)  # softened top rim + hole rim

# ---------------- hollow square legs ----------------
def make_leg(x, y):
    outer = (cq.Workplane("XY")
             .box(LEG, LEG, LEG_H + EMBED, centered=(True, True, False))
             .translate((x, y, 0)))
    outer = outer.edges("|Z").fillet(FIL)
    cavity = (cq.Workplane("XY")
              .box(LEG - 2 * WALL, LEG - 2 * WALL, LEG_H + 2 * EMBED + 4.0,
                   centered=(True, True, False))
              .translate((x, y, -1.0)))          # open at the floor, closed by plate
    return outer.cut(cavity)

legs = [make_leg(sx * LEG_CX, sy * LEG_CY)
        for sx in (-1, 1) for sy in (-1, 1)]

# ---------------- front & rear cross-brace rails ----------------
def make_rail(y):
    return (cq.Workplane("XY")
            .box(W - 2 * LEG + 2 * RAIL_EXT, RAIL, RAIL + EMBED,
                 centered=(True, True, False))
            .translate((0, y, PLATE_Z0 - RAIL)))

rails = [make_rail(-RAIL_CY), make_rail(RAIL_CY)]

# ---------------- assemble into one rigid frame ----------------
result = top
for p in legs + rails:
    result = result.union(p)
result = result.clean()