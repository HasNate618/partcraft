import cadquery as cq

# ---- dimensions (mm) ----
L, W, H = 160.0, 110.0, 60.0     # outer length, width, height
t = 3.0                          # wall / floor thickness
rc = 12.0                        # outer vertical corner radius
div_t = 2.5                      # divider thickness
div_top = H - 6.0                # dividers slightly below rim
notch_w = 10.0                   # ribbon slot width
notch_r = 5.0                    # slot end radius
notch_depth = 12.0               # slot depth from rim
notch_xs = (-54.0, 0.0, 54.0)    # slot x positions (compartment centres)

# ---- outer shell with rounded corners and eased bottom edge ----
outer = cq.Workplane("XY").rect(L, W).extrude(H).edges("|Z").fillet(rc)
outer = outer.faces("<Z").edges().chamfer(1.2)

# ---- inner cavity (uniform wall thickness, rounded inner corners) ----
cavity = (
    cq.Workplane("XY")
    .workplane(offset=t)
    .rect(L - 2 * t, W - 2 * t)
    .extrude(H)
    .edges("|Z")
    .fillet(rc - t)
)
box = outer.cut(cavity)

# ---- two dividers -> three compartments for separate ribbons ----
for x in (-30.0, 30.0):
    div = (
        cq.Workplane("XY")
        .box(div_t, W - 2 * t, div_top - t)
        .translate((x, 0.0, t + (div_top - t) / 2.0))
    )
    box = box.union(div)

# ---- U-shaped ribbon feed slots through the front wall ----
solids = []
y0 = -W / 2.0 - 1.0
th = t + 2.0
for x in notch_xs:
    rect = cq.Solid.makeBox(
        notch_w, th, (H + 2.0) - (H - notch_depth),
        cq.Vector(x - notch_w / 2.0, y0, H - notch_depth),
    )
    cyl = cq.Solid.makeCylinder(
        notch_r, th,
        cq.Vector(x, y0, H - notch_depth),
        cq.Vector(0, 1, 0),
    )
    solids.append(rect.fuse(cyl))

tool = solids[0]
for s in solids[1:]:
    tool = tool.fuse(s)

box = box.cut(cq.Workplane(obj=tool))

result = box