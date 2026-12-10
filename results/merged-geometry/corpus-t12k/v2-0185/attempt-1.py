import cadquery as cq

# ----------------------------------------------------------------------
# Freezer bag filling frame
#   outer 200 x 150 x 3 mm plate, 160 x 110 central opening (20 mm border)
#   four 15 mm bag clips with 2 mm grip gaps, two dia 10 finger holes
# ----------------------------------------------------------------------
W, H, T = 200.0, 150.0, 3.0          # outer size / thickness
OW, OH = 160.0, 110.0                # central opening
HW, HH = OW / 2.0, OH / 2.0          # 80 / 55  (inside faces)

# --- frame ring -------------------------------------------------------
frame = cq.Workplane("XY").box(W, H, T, centered=(True, True, False))
frame = frame.cut(
    cq.Workplane("XY")
    .box(OW, OH, 2 * T, centered=(True, True, False))
    .translate((0, 0, -T / 2))
)
# soften the four outer and four inner vertical corners
frame = frame.edges("|Z").fillet(5.0)

# --- finger holes (dia 10) at the two top corners ---------------------
HX = W / 2 - 15.0                    # 85 -> 10 mm from outer edge, 5 mm wall
HY = H / 2 - 10.0                    # 65 -> centred in the 20 mm top border
holes = (
    cq.Workplane("XY")
    .pushPoints([(-HX, HY), (HX, HY)])
    .circle(5.0)
    .extrude(T + 2.0)
    .translate((0, 0, -1.0))
)
frame = frame.cut(holes)

# --- bag clips --------------------------------------------------------
# local frame of reference: inner edge lies on y = 0, clip grows towards -y
CLIP_L = 15.0        # projection into the opening
CLIP_W = 24.0        # width along the edge
GAP = 2.0            # bag-edge grip gap between the two jaws
JAW = 1.5            # upper jaw thickness
RISER_L = 4.0        # length of the riser that closes the gap at the root


def clip():
    """one clip: lower jaw (frame level) + riser + 2 mm-gap upper jaw"""
    lower = (
        cq.Workplane("XY")
        .box(CLIP_W, CLIP_L + 1.0, T, centered=(True, True, True))
        .translate((0, -(CLIP_L - 1.0) / 2.0, T / 2.0))       # y -15..+1, z 0..3
    )
    riser = (
        cq.Workplane("XY")
        .box(CLIP_W, RISER_L + 0.5, 3.5, centered=(True, True, True))
        .translate((0, -(RISER_L - 0.5) / 2.0, 3.75))         # y -4..0.5, z 2..5.5
    )
    upper = (
        cq.Workplane("XY")
        .box(CLIP_W, CLIP_L + 0.5, JAW, centered=(True, True, True))
        .translate((0, -(CLIP_L - 0.5) / 2.0, T + GAP + JAW / 2.0))  # z 5..6.5
    )
    return lower.union(riser).union(upper)


result = frame
# (rotation about Z, translation of the inner edge)
for ang, (tx, ty) in ((0.0, (0.0, HH)),        # top edge, grows -Y
                      (180.0, (0.0, -HH)),     # bottom edge, grows +Y
                      (90.0, (-HW, 0.0)),      # left edge, grows +X
                      (-90.0, (HW, 0.0))):     # right edge, grows -X
    result = result.union(
        clip().rotate((0, 0, 0), (0, 0, 1), ang).translate((tx, ty, 0.0))
    )

result = result.clean()