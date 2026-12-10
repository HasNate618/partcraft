import cadquery as cq

# ---- parameters -------------------------------------------------------------
L = 90.0          # outer length (X)
W = 90.0          # outer width  (Y)
H = 50.0          # outer height (Z)
t = 2.5           # wall / floor thickness
r_out = 5.0       # outer vertical corner radius

notch_w = 30.0    # access recess width  (along X)
notch_d = 10.0    # access recess depth  (down from the rim)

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
# cutter spans the full wall thickness and 1 mm beyond both faces
notch = (
    cq.Workplane("XY")
    .box(notch_w, t + 2.0, notch_d + 1.0, centered=(True, True, False))
    .translate((0.0, W / 2 - t / 2, H - notch_d))
)

box = box.cut(notch)

# soften the two inner bottom corners of the recess so fingers / contents
# slide out easily and the notch corners are not sharp
recess_floor = (
    box.faces(">Z[-2]")
    .edges("%CIRCLE or %LINE")
)
# (fillet kept conservative to stay robust)
try:
    box = box.faces(cq.selectors.BoxSelector((-notch_w, W / 2 - t - 1, H - notch_d - 1),
                                             (notch_w, W / 2 + 1, H - notch_d + 1))).edges("|X").fillet(1.0)
except Exception:
    pass

result = box