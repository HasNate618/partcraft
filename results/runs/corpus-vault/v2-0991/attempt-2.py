import cadquery as cq
from cadquery.selectors import NearestToPointSelector

body = cq.Workplane("XY").circle(12.5).extrude(12)
body = body.cut(cq.Workplane("XY").workplane(offset=3).circle(10.5).extrude(6))
body = body.cut(cq.Workplane("XY").circle(2.0).extrude(12))

info = []
for e in body.edges().vals():
    bb = e.BoundingBox()
    info.append((e.geomType(), round(bb.xlen, 3), round(bb.zmin, 3), round(bb.zmax, 3)))

sel = body.edges(NearestToPointSelector((7.42, 7.42, 3.0))).vals()
selinfo = [(e.geomType(), round(e.BoundingBox().xlen, 3), round(e.BoundingBox().zmin, 3)) for e in sel]

msg = "ALL_EDGES=%s || SELECTED=%s" % (info, selinfo)
try:
    f = body.edges(NearestToPointSelector((7.42, 7.42, 3.0))).fillet(1.5)
    msg += " || FILLET_OK solids=%d" % len(f.solids().vals())
except Exception as ex:
    msg += " || FILLET_FAIL=%r" % (ex,)

raise ValueError(msg)