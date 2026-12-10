import cadquery as cq

W, D, H = 50.0, 60.0, 80.0     # outer width (X), depth (Y), height (Z)
T = 3.0                         # side wall thickness
TB = 4.0                        # base thickness
R_OUT = 6.0                     # outer vertical corner radius
R_IN = R_OUT - T                # inner vertical corner radius -> wall stays 3 mm

# ---- outer shell: back face on y=0 (flat, wall-mounting face), base on z=0
outer = cq.Workplane("XY").box(W, D, H, centered=(True, False, False))
outer = outer.edges("|Z").fillet(R_OUT)

# ---- open-top cavity, 3 mm walls all round, 4 mm floor
cavity = (
    cq.Workplane("XY")
    .box(W - 2 * T, D - 2 * T, H - TB + 1.0, centered=(True, False, False))
    .translate((0, T, TB))
)
cavity = cavity.edges("|Z").fillet(R_IN)          # inner vertical corners
cavity = cavity.faces("<Z").edges().fillet(2.0)   # rounded inner bottom

# ---- three 4 mm mounting holes through the 3 mm back flange wall
holes = (
    cq.Workplane("XZ")
    .pushPoints([(0.0, 68.0), (-16.0, 12.0), (16.0, 12.0)])
    .circle(2.0)
    .extrude(8.0, both=True)
)

result = outer.cut(cavity).cut(holes)

# soften the rim so the open top isn't a knife edge
try:
    result = result.faces(">Z").chamfer(0.8)
except Exception:
    pass