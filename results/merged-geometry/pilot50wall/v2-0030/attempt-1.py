import cadquery as cq

# ---- parameters (mm) ----
L, W = 70.0, 30.0          # length, width
H_THICK, H_THIN = 20.0, 3.0  # wedge heights at thick / thin end
NOTCH_D, NOTCH_X = 10.0, 24.0  # thumb notch diameter, centre distance from thick end
HOLE_D, HOLE_X, HOLE_Z = 5.0, 12.0, 12.0  # lanyard hole

# ---- wedge body: profile in XZ, extruded across the width ----
profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(L, 0)
    .lineTo(L, H_THIN)
    .lineTo(0, H_THICK)
    .close()
)
body = profile.extrude(W).translate((0, W / 2, 0))

# soften the four base edges (print bed contact)
body = body.edges(
    cq.selectors.BoxSelector((-1, -W, -0.6), (L + 1, W, 0.6))
).fillet(1.0)

# ---- thumb notch: 10 mm diameter scallop across the top face ----
h_at = H_THICK - (NOTCH_X / L) * (H_THICK - H_THIN)
notch = (
    cq.Workplane("XZ")
    .center(NOTCH_X, h_at)
    .circle(NOTCH_D / 2)
    .extrude(W + 10)
    .translate((0, W / 2 + 5, 0))
)

# ---- lanyard hole: 5 mm through the width at the thick end ----
lanyard = (
    cq.Workplane("XZ")
    .center(HOLE_X, HOLE_Z)
    .circle(HOLE_D / 2)
    .extrude(W + 10)
    .translate((0, W / 2 + 5, 0))
)

result = body.cut(notch).cut(lanyard)