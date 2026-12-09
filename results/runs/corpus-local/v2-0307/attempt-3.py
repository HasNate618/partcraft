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
result = body

print("solids:", len(result.solids().vals()))
print("faces:", len(result.faces().vals()))
print("edges:", len(result.edges().vals()))
for e in result.edges().vals():
    bb = e.BoundingBox()
    print("edge", e.geomType(), round(bb.xmin,2), round(bb.xmax,2),
          round(bb.ymin,2), round(bb.ymax,2), round(bb.zmin,2), round(bb.zmax,2))