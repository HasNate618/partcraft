import cadquery as cq

# ---------------- parameters (mm) ----------------
L       = 120.0              # overall length (X)
BASE_W  = 52.0               # base depth (Y)
BASE_H  = 6.0                # base thickness
BODY_W  = 34.0               # comb body depth (Y)
BODY_H  = 34.0               # comb body height above base
TOP_Z   = BASE_H + BODY_H    # 40

SLOT_TOP = 8.0               # slot width at the top face
SLOT_BOT = 2.6               # slot width at the seat
SLOT_Y0  = 8.0               # back of slot
SLOT_Y1  = BODY_W            # front of slot (front face of body)

SLOT_X = [18.0, 39.0, 60.0, 81.0, 102.0]

def slot_width(z):
    return SLOT_BOT + (SLOT_TOP - SLOT_BOT) * (z - BASE_H) / BODY_H

# ---------------- base plate ----------------
base = (cq.Workplane("XY")
        .box(L, BASE_W, BASE_H, centered=False)
        .edges("|Z").fillet(5.0))

# ---------------- comb body ----------------
body = (cq.Workplane("XY").workplane(offset=BASE_H)
        .box(L, BODY_W, BODY_H, centered=False)
        .edges("|Z").fillet(4.0))
body = body.faces(">Z").edges().fillet(1.5)

part = base.union(body)

# ---------------- self-locking V slots ----------------
for cx in SLOT_X:
    z0 = BASE_H - 0.5
    z1 = TOP_Z + 1.0
    w0 = slot_width(z0)
    w1 = slot_width(z1)
    pts = [(cx - w0 / 2, z0), (cx + w0 / 2, z0),
           (cx + w1 / 2, z1), (cx - w1 / 2, z1)]
    cutter = (cq.Workplane("XZ", origin=(0, SLOT_Y1 + 1.0, 0))
              .polyline(pts).close()
              .extrude(SLOT_Y1 + 1.0 - SLOT_Y0))
    part = part.cut(cutter)

# ---------------- adhesive tape recess in the underside ----------------
recess = (cq.Workplane("XY", origin=(L / 2.0, 22.0, 0.0))
          .box(104.0, 26.0, 1.2, centered=(True, True, False)))
part = part.cut(recess)

# ---------------- optional screw fixing (2x countersunk) ----------------
for xh in (16.0, L - 16.0):
    shaft = (cq.Workplane("XY", origin=(xh, 43.0, BASE_H))
             .circle(2.25)
             .extrude(-BASE_H - 1.0))
    cbore = (cq.Workplane("XY", origin=(xh, 43.0, BASE_H))
             .circle(4.3)
             .extrude(-2.6))
    part = part.cut(shaft).cut(cbore)

result = part

print("volume", result.val().Volume())
bb = result.val().BoundingBox()
print("bbox", bb.xlen, bb.ylen, bb.zlen)