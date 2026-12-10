import cadquery as cq

W, D, H = 110.0, 90.0, 140.0   # outer width (X), depth (Y), height (Z)
T = 2.5                         # wall thickness
FLOOR = 3.0                     # floor thickness
R = 10.0                        # vertical corner radius

# ---- outer body -------------------------------------------------------
outer = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))
outer = outer.edges("|Z").fillet(R)

# ---- inner cavity (walls 2.5, floor 3, closed lid 2.5) ----------------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .box(W - 2 * T, D - 2 * T, H - FLOOR - T, centered=(True, True, False))
    .edges("|Z")
    .fillet(R - T)
)

body = outer.cut(cavity)

# ---- 60 x 15 opening in the front face, 60 mm up from the base --------
# front face is at y = -D/2 ; slot spans the full 2.5 mm wall
slot = (
    cq.Workplane("XY")
    .box(60.0, 10.0, 15.0, centered=(True, True, False))
    .translate((0.0, -D / 2, 60.0))   # y: -50 .. -40, fully through the 2.5 wall
)

result = body.cut(slot).clean()