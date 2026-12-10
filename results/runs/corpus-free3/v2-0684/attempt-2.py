import cadquery as cq
from cadquery import Selector

floor_t, rim_h = 5.0, 42.0
r_out_b, r_out_t, r_in = 44.0, 42.0, 39.0
r_core, post_h, r_bore = 24.0, 40.0, 9.0

pts = [(r_bore, 0.0), (r_out_b, 0.0), (r_out_t, rim_h), (r_in, rim_h),
       (r_in, floor_t), (r_core, floor_t), (r_core, post_h), (r_bore, post_h)]

body = cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 0, 1))

info = []
for e in body.edges().vals():
    bb = e.BoundingBox()
    info.append("%s x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]" %
                (e.geomType()[:4], bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
raise RuntimeError("NSOLIDS=%d NEDGES=%d :: %s" % (len(body.solids().vals()), len(info), " | ".join(info)))