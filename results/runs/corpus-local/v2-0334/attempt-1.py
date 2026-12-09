import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W = 130.0, 95.0        # overall width (X), depth (Y)
H, Hf = 100.0, 58.0       # wall height at back / front
wall, floor_t = 3.0, 4.0  # wall and floor thickness
rc = 16.0                 # outer corner radius in plan
slope_start = 18.0        # Y where the sloping rim begins (back flat rim depth)
base_f, rim_f = 5.0, 1.0  # base fillet, rim fillet

# ---------------- outer prism, rounded corners in plan ----------------
prism = (
    cq.Workplane("XY")
    .rect(L - 2 * rc, W - 2 * rc)
    .extrude(H + 30)
    .edges("|Z").fillet(rc)
)

# ---------------- side silhouette: low front, full height at back ----------------
prof = (
    cq.Workplane("YZ")
    .moveTo(-W / 2, 0)
    .lineTo(W / 2, 0)
    .lineTo(W / 2, H)
    .lineTo(slope_start, H)
    .lineTo(-W / 2, Hf)
    .close()
    .extrude(L + 30, both=True)
)

body = prism.intersect(prof)

# ---------------- hollow it out (open top) ----------------
cav = (
    cq.Workplane("XY")
    .rect(L - 2 * rc, W - 2 * rc)
    .extrude(H + 30)
    .edges("|Z").fillet(rc - wall)
    .translate((0, 0, floor_t))
)
body = body.cut(cav)

# ---------------- rounded base ----------------
body = (
    body.faces(
        cq.selectors.BoxSelector((-L, -W, -1.0), (L, W, 0.5), boundingbox=True)
    ).edges().fillet(base_f)
)

# ---------------- softened rim ----------------
body = (
    body.edges(
        cq.selectors.BoxSelector((-L, -W, Hf - 3.0), (L, W, H + 10.0), boundingbox=True)
    ).fillet(rim_f)
)

# ---------------- recessed label panel on the front ----------------
label = (
    cq.Workplane("XZ", origin=(0, -W / 2, 0))
    .center(0, 30)
    .rect(78, 26)
    .extrude(1.6, both=True)
    .edges("|Y").fillet(5)
)
body = body.cut(label)

result = body