import cadquery as cq

# Slide-off cover for a 4x AA battery pack (single row).
# Assumed pack body: ~58 x 16 x 15 mm; AA cell 14.5 dia x 50.5 long.
# Springs protrude ~3 mm at each end of the pack; the through-cavity
# is 66 mm long and 17 mm tall so springs and cells never bottom out.

L = 66.0    # outer length (X) - covers pack body + spring clearance
W = 20.0    # outer width  (Y)
H = 19.0    # outer height (Z)
CAV_W = 17.0
CAV_H = 17.0
WALL = 1.0  # top/bottom wall thickness

# --- main sleeve ---
outer = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
outer = outer.edges("|Z").fillet(2.0)          # round the four long corners

cavity = (
    cq.Workplane("XY")
    .box(L + 4, CAV_W, CAV_H, centered=(True, True, False))
    .translate((0, 0, WALL))
)
cover = outer.cut(cavity)

# --- lead-in chamfers on both open ends so it slides on/off easily ---
for x0, x1 in ((-L/2 - 0.1, -L/2 + 1.5), (L/2 - 1.5, L/2 + 0.1)):
    cover = cover.edges(
        cq.selectors.BoxSelector((x0, -W/2 - 0.1, -0.1),
                                 (x1,  W/2 + 0.1, H + 0.1))
    ).chamfer(0.6)

# --- grip ridge: raised transverse rib near the pull-off end ---
ridge_w = 5.0     # rib width along X
ridge_h = 2.2     # rib height above the top face
ridge_x = L/2 - 9 # placed near one end

ridge = (
    cq.Workplane("XY")
    .box(ridge_w, W, ridge_h, centered=(True, True, False))
    .translate((ridge_x, 0, H))
)
# chamfer the rib's top edges so it grips the thumb and prints cleanly
ridge = ridge.edges(">Z").chamfer(1.0)

# second smaller ridge as a thumb stop / anti-slip pair
ridge2 = (
    cq.Workplane("XY")
    .box(ridge_w, W, ridge_h * 0.7, centered=(True, True, False))
    .translate((ridge_x - ridge_w - 3, 0, H))
    .edges(">Z")
    .chamfer(0.8)
)

result = cover.union(ridge).union(ridge2)

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen)