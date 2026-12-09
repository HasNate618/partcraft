import cadquery as cq

# =====================================================================
#  Desk-edge phone-cable holder
#  Orientation below = PRINT orientation (+Z is the build direction,
#  the part sits flat on the bed, no supports needed).
#  In use the part is rotated 90 deg about Y:  use_x = print_z, use_z = -print_x
# =====================================================================

GAP      = 19.0     # desk thickness the clamp grips
WALL_T   = 3.2      # jaw plate thickness
WIDTH    = 26.0     # width along the desk edge (Y)
BASE_T   = 3.0      # spine / base plate thickness

TOP_LEN  = 27.0     # top jaw reach over the desk
BOT_LEN  = 17.0     # bottom jaw reach under the desk

CLIP_X0  = -14.2    # clip block outer face
CLIP_X1  = -3.2     # clip block face against the top jaw
CLIP_HW  = 5.0      # clip block half width (Y)
CLIP_Z1  = 14.0     # clip block height (along the cable)

BORE_R   = 2.5      # cable bore radius (5.0 dia)
BORE_CX  = -8.7     # bore centre
NECK_HW  = 2.1      # snap-neck half width (4.2 slot)


def blk(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


base_x1 = GAP + WALL_T          # 22.2
hw      = WIDTH / 2.0

base  = blk(-WALL_T, base_x1, -hw, hw, 0.0, BASE_T)
jaw_t = blk(-WALL_T, 0.0,     -hw, hw, BASE_T, BASE_T + TOP_LEN)
jaw_b = blk(GAP,     base_x1, -hw, hw, BASE_T, BASE_T + BOT_LEN)
clip  = blk(CLIP_X0, CLIP_X1, -CLIP_HW, CLIP_HW, 0.0, CLIP_Z1)

body = base.union(jaw_t).union(jaw_b).union(clip)

# ---- lead-in chamfers so the clamp slides onto the desk ----
zt = BASE_T + TOP_LEN
body = body.edges(cq.selectors.BoxSelector(
    (-0.6, -hw - 1, zt - 0.6), (0.6, hw + 1, zt + 0.6))).chamfer(1.4)

zb = BASE_T + BOT_LEN
body = body.edges(cq.selectors.BoxSelector(
    (GAP - 0.6, -hw - 1, zb - 0.6), (GAP + 0.6, hw + 1, zb + 0.6))).chamfer(1.4)

# ---- cable channel: vertical bore + snap-in neck ----
bore = (cq.Workplane("XY").circle(BORE_R).extrude(CLIP_Z1 + 6)
        .translate((BORE_CX, 0, -3)))
neck = blk(CLIP_X0 - 2.0, BORE_CX, -NECK_HW, NECK_HW, -3, CLIP_Z1 + 3)
body = body.cut(bore).cut(neck)

# ---- soften the two clip-mouth lips (vertical edges at the outer face) ----
body = body.edges(cq.selectors.BoxSelector(
    (CLIP_X0 - 0.6, NECK_HW - 0.6, CLIP_Z1 - 0.6),
    (CLIP_X0 + 0.6, CLIP_HW + 1.0, CLIP_Z1 + 0.6))).chamfer(1.0)
body = body.edges(cq.selectors.BoxSelector(
    (CLIP_X0 - 0.6, -CLIP_HW - 1.0, CLIP_Z1 - 0.6),
    (CLIP_X0 + 0.6, -NECK_HW + 0.6, CLIP_Z1 + 0.6))).chamfer(1.0)

result = body.clean()

print(result.val().isValid())
print(result.val().Volume())