import cadquery as cq

msgs = []

# probe A: simple line-only closed profile, revolved
pa = cq.Workplane("XZ").moveTo(0, 0).lineTo(10, 0).lineTo(10, 5).lineTo(0, 5).close()
try:
    sa = pa.revolve(360, (0, 0, 0), (0, 0, 1))
    msgs.append("A vol=%.1f" % sa.val().Volume())
except Exception as e:
    msgs.append("A ERR %s" % e)

# probe B: profile containing a threePointArc, check wire structure
pb = (cq.Workplane("XZ").moveTo(0, 0).lineTo(10, 0)
      .threePointArc((10.7, 0.7), (11, 2)).lineTo(11, 5).lineTo(0, 5).close())
try:
    ws = pb.wires().vals()
    msgs.append("B wires=%d closed=%s" % (len(ws), [w.isClosed() for w in ws]))
    sb = pb.revolve(360, (0, 0, 0), (0, 0, 1))
    msgs.append("B vol=%.1f" % sb.val().Volume())
except Exception as e:
    msgs.append("B ERR %s" % e)

raise ValueError(" || ".join(msgs))