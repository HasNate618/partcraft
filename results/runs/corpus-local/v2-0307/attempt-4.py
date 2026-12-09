import cadquery as cq

r_bot, r_top, h = 34.0, 46.0, 18.0
rim_w = 4.0
r_in_top = r_top - rim_w
r_in_bot, floor_t = 30.0, 4.0
peg_r, peg_h, peg_top, flare_r = 4.5, 18.0, 21.0, 8.0

prof = (
    cq.Workplane("XZ")
    .moveTo(0.0, peg_top)
    .threePointArc((3.3, 20.3), (peg_r, peg_h))
    .lineTo(peg_r, 9.0)
    .lineTo(flare_r, floor_t)
    .lineTo(r_in_bot, floor_t)
    .lineTo(r_in_top, h)
    .lineTo(r_top, h)
    .lineTo(r_bot, 0.0)
    .lineTo(0.0, 0.0)
    .close()
)

body = prof.revolve(360, (0, 0, 0), (0, 1, 0))

body = body.edges(cq.selectors.NearestToPointSelector((r_bot, 0.0, 0.0))).fillet(5.0)
result = body