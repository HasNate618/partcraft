import cadquery as cq
import math

BASE_R, BASE_T, H = 45.0, 4.0, 60.0
BEAD_R = 3.0
Z_BEAD = H - BEAD_R
BORE_TOP, GRIP_R = 10.3, 9.1
Z_GRIP = Z_BEAD - 15.0
BODY_TOP, BODY_BOT = BORE_TOP + 2.0 * BEAD_R, 18.0
SLOT_W, SLOT_H, SLOT_X0, SLOT_X1 = 8.0, 25.0, -2.0, 25.0

stage = "revolve"
body = (
    cq.Workplane("XZ")
    .moveTo(GRIP_R, 0)
    .lineTo(BASE_R, 0)
    .lineTo(BASE_R, BASE_T)
    .lineTo(BODY_BOT, BASE_T)
    .lineTo(BODY_TOP, Z_BEAD)
    .threePointArc((BORE_TOP + BEAD_R, H), (BORE_TOP, Z_BEAD))
    .lineTo(GRIP_R, Z_GRIP)
    .lineTo(GRIP_R, 0)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)
if not body.val().isValid():
    raise ValueError("invalid after revolve")

class Band(cq.Selector):
    def __init__(self, z0, z1, r0, r1):
        self.z0, self.z1, self.r0, self.r1 = z0, z1, r0, r1
    def filter(self, objectList):
        out = []
        for e in objectList:
            b = e.BoundingBox()
            if b.zmin < self.z0 - 1e-4 or b.zmax > self.z1 + 1e-4:
                continue
            r = max(abs(b.xmin), abs(b.xmax), abs(b.ymin), abs(b.ymax))
            if self.r0 - 1e-3 <= r <= self.r1 + 1e-3:
                out.append(e)
        return out

for name, sel, rad in [
    ("f_botrim", Band(-0.01, 0.01, BASE_R - 0.1, BASE_R + 0.1), 1.5),
    ("f_toprim", Band(BASE_T - 0.01, BASE_T + 0.01, BASE_R - 0.1, BASE_R + 0.1), 1.5),
    ("f_blend", Band(BASE_T - 0.01, BASE_T + 0.01, BODY_BOT - 0.1, BODY_BOT + 0.1), 3.0),
    ("f_borebot", Band(-0.01, 0.01, GRIP_R - 0.1, GRIP_R + 0.1), 1.0),
]:
    stage = name
    e = body.edges(sel)
    if len(e.vals()) != 1:
        raise ValueError("%s: expected 1 edge, got %d" % (name, len(e.vals())))
    body = e.fillet(rad)
    if not body.val().isValid():
        raise ValueError("invalid after " + name)

slot = (cq.Workplane("XY").box(SLOT_X1 - SLOT_X0, SLOT_W, SLOT_H)
        .translate(((SLOT_X1 + SLOT_X0) / 2.0, 0.0, SLOT_H / 2.0)))
cutter = slot
for i in (1, 2, 3):
    cutter = cutter.union(slot.rotate((0, 0, 0), (0, 0, 1), 90 * i))
stage = "slots"
body = body.cut(cutter)
if not body.val().isValid():
    raise ValueError("invalid after slots")
if stage == "slots":
    raise ValueError("all good up to slots, faces=%d edges=%d" % (len(body.faces().vals()), len(body.edges().vals())))
result = body