import cadquery as cq

# ---------- dimensions (mm) ----------
r_bot      = 34.0     # outer radius at the base
r_top      = 46.0     # outer radius at the rim  (92 mm across the top)
h          = 18.0     # rim height
rim_w      = 4.0      # radial rim wall thickness
r_in_top   = r_top - rim_w
r_in_bot   = 30.0     # interior floor radius
floor_t    = 4.0      # floor thickness
peg_r      = 4.5      # central ring peg radius
peg_h      = 18.0     # where the peg's straight wall ends
peg_top    = 21.0     # dome top of the peg
flare_r    = 8.0      # flare radius where the peg meets the floor

# ---------- revolved cross section (XZ plane, x = radius, y = height) ----------
prof = (
    cq.Workplane("XZ")
    .moveTo(0.0, peg_top)                       # dome apex on the axis
    .threePointArc((3.3, 20.3), (peg_r, peg_h)) # rounded peg head, tangent to wall
    .lineTo(peg_r, 9.0)                         # peg shank
    .lineTo(flare_r, floor_t)                   # flare into the floor
    .lineTo(r_in_bot, floor_t)                  # dish floor
    .lineTo(r_in_top, h)                        # inner bowl wall
    .lineTo(r_top, h)                           # rim top
    .lineTo(r_bot, 0.0)                         # outer flared wall
    .lineTo(0.0, 0.0)                           # underside
    .close()
)

body = prof.revolve(360, (0, 0, 0), (0, 1, 0))

# ---------- soften the handling edges (3D fillets on the revolved solid) ----------
for pt, rad in [
    ((r_bot, 0.0, 0.0),          5.0),   # base edge
    ((r_top, 0.0, h),            1.5),   # rim outer lip
    ((r_in_top, 0.0, h),         1.5),   # rim inner lip
    ((r_in_bot, 0.0, floor_t),   5.0),   # floor / wall corner
    ((flare_r, 0.0, floor_t),    2.0),   # peg flare base
]:
    body = body.edges(cq.selectors.NearestToPointSelector(pt)).fillet(rad)

result = body