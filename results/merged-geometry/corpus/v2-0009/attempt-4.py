import inspect
import cadquery as cq

msgs = []
for name in ["revolve", "fillet", "chamfer", "close", "extrude", "cutBlind", "wires", "toPending"]:
    try:
        msgs.append("%s%s" % (name, inspect.signature(getattr(cq.Workplane, name))))
    except Exception as e:
        msgs.append("%s ERR %s" % (name, e))


def prof(do_close):
    w = cq.Workplane("XZ").moveTo(0, 0).lineTo(10, 0).lineTo(10, 5).lineTo(0, 5)
    return w.close() if do_close else w


def vol_of(builder):
    try:
        s = builder()
        return "vol=%.1f" % s.val().Volume()
    except Exception as e:
        return "ERR %s" % e


msgs.append("t1 " + vol_of(lambda: prof(False).revolve(360, (0, 0, 0), (0, 0, 1))))
msgs.append("t2 " + vol_of(lambda: prof(False).revolve(360, (0, 0, 0), (0, 1, 0))))
msgs.append("t3 " + vol_of(lambda: prof(True).revolve(360, (0, 0, 0), (0, 0, 1))))
msgs.append("t4 " + vol_of(lambda: prof(True).wires().toPending().revolve(360, (0, 0, 0), (0, 0, 1))))
msgs.append("t5 " + vol_of(lambda: prof(True).revolve(360, (0, 0, 0), (0, 0, 1)).val().Volume() and prof(True).revolve(360, (0, 0, 0), (0, 0, 1))))

raise ValueError(" || ".join(msgs))