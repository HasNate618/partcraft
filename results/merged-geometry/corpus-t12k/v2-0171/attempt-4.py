import cadquery as cq

prof = (
    cq.Workplane("XZ")
    .moveTo(3, 0)
    .lineTo(70, 0)
    .lineTo(70, 18)
    .lineTo(67, 18)
    .lineTo(67, 8)
    .lineTo(55, 8)
    .lineTo(55, 4)
    .lineTo(3, 4)
    .close()
)
body = prof.revolve(360, (0, 0, 0), (0, 0, 1))

info = []
info.append("n_edges=%d" % len(body.edges().vals()))
for e in body.edges().vals():
    bb = e.BoundingBox()
    info.append(
        "%s z[%.2f,%.2f] x[%.2f,%.2f] c=%s r=%.2f"
        % (e.geomType(), bb.zmin, bb.zmax, bb.xmin, bb.xmax,
           e.Center().toTuple(), e.Length())
    )
raise ValueError(" || ".join(info))