import cadquery as cq
from cadquery.selectors import BoxSelector

# ---- parameters -------------------------------------------------------------
L, W, H = 90.0, 90.0, 50.0    # outer length / width / height
t = 2.5                        # wall & floor thickness
r_out = 5.0                    # outer vertical corner radius

notch_w = 30.0                 # access recess width (along X)
notch_d = 10.0                 # access recess depth (down from the rim)
f = 1.0                        # softening radius on the recess edges

# ---- outer shell ------------------------------------------------------------
outer = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z")
    .fillet(r_out)
)

# ---- inner cavity (open top) ------------------------------------------------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=t)
    .rect(L - 2 * t, W - 2 * t)
    .extrude(H)
    .edges("|Z")
    .fillet(r_out - t)
)

box = outer.cut(cavity)

# ---- access recess in the +Y side wall -------------------------------------
# cutter runs through the full wall thickness (+1 mm each side) and
# 1 mm above the rim so the cut is clean
notch = (
    cq.Workplane("XY")
    .box(notch_w, t + 2.0, notch_d + 1.0, centered=(True, True, False))
    .translate((0.0, W / 2 - t / 2, H - notch_d))
)
box = box.cut(notch)

# ---- soften the recess (floor of the recess + its vertical side edges) -----
floor_edges = BoxSelector(
    (-notch_w / 2 - 0.2, W / 2 - t - 0.5, H - notch_d - 0.5),
    ( notch_w / 2 + 0.2, W / 2 + 0.5, H - notch_d + 0.5),
)
side_edges = BoxSelector(
    (-notch_w / 2 - 0.5, W / 2 - t - 0.5, H - notch_d + 0.2),
    ( notch_w / 2 + 0.5, W / 2 + 0.5, H + 0.5),
)

box = box.edges(floor_edges).edges("|X").fillet(f)
box = box.edges(side_edges).edges("|Z").fillet(f)

result = box