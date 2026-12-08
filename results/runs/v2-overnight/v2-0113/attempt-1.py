import cadquery as cq

# ESP8266 Wemos D1 mini style enclosure: wall-mount base with keyhole slots,
# snap-fit clip lid, antenna end left open. All dimensions in mm.
# Board assumed 34.3 x 25.4 x 1.6, antenna at +X end, USB at -X end.

L, W = 40.0, 31.0          # outer footprint
BASE_H = 14.0              # base wall height
BOT = 4.0                  # base floor thickness (4 mm so keyhole recesses fit)
WALL = 2.0                 # side wall thickness
CAV_L, CAV_W = 36.0, 27.0  # cavity (0.85 mm clearance per side around board)
LID_T = 2.0                # lid top plate thickness

# ---------------- BASE ----------------
base = cq.Workplane("XY").box(L, W, BASE_H, centered=(True, True, False))
# cavity
base = base.cut(cq.Workplane("XY").box(CAV_L, CAV_W, BASE_H - BOT + 1,
                                       centered=(True, True, False)).translate((0, 0, BOT)))
# board standoffs (4x, dia 6, 4 mm tall, 2.2 pilot holes for self-tapping screws)
for sx in (12, -12):
    for sy in (8, -8):
        base = base.union(cq.Workplane("XY").circle(3.0).extrude(4.0)
                          .translate((sx, sy, BOT)))
        base = base.cut(cq.Workplane("XY").circle(1.1).extrude(4.0)
                        .translate((sx, sy, BOT + 0.5)))

# keyhole slots through the floor: 8 mm head hole + 4.5 mm slot, 24 mm apart
for x0 in (12, -12):
    key = cq.Workplane("XY").moveTo(x0, -3).circle(4.0).extrude(BOT)
    key = key.union(cq.Workplane("XY").moveTo(x0, 1).rect(4.5, 8).extrude(BOT))
    key = key.union(cq.Workplane("XY").moveTo(x0, 5).circle(2.25).extrude(BOT))
    base = base.cut(key)
    # inside recess so screw heads sit below the board plane
    base = base.cut(cq.Workplane("XY").moveTo(x0, 0).rect(12, 16).extrude(2.5)
                    .translate((0, 0, BOT - 2.5)))

# snap windows in the long walls (lid bumps engage these)
for xc in (8, -8):
    for s in (1, -1):
        base = base.cut(cq.Workplane("XY").box(9, 3, 2)
                        .translate((xc, s * 14.5, 11.6)))

# USB opening in the -X wall
base = base.cut(cq.Workplane("XY").box(3, 13, 4.5).translate((-19, 0, 10.75)))

# ---------------- LID ----------------
lid = cq.Workplane("XY").box(L, W, LID_T, centered=(True, True, False)).translate((0, 0, BASE_H))
# alignment plug into the cavity
plug = cq.Workplane("XY").box(35.4, 26.4, 4.2, centered=(True, True, False)).translate((0, 0, 9.8))
plug = plug.cut(cq.Workplane("XY").box(32.4, 23.4, 5, centered=(True, True, False))
                .translate((0, 0, 9.0)))
# notch so the plug clears the USB connector
plug = plug.cut(cq.Workplane("XY").box(3, 13, 4.6).translate((-17, 0, 11.7)))
# U-slots freeing four cantilever snap tabs (8 mm wide, 1.5 mm thick)
for xc in (8, -8):
    for dx in (-4.5, 4.5):
        for s in (1, -1):
            plug = plug.cut(cq.Workplane("XY").box(1, 2.5, 3.2)
                            .translate((xc + dx, s * 12.75, 11.4)))
lid = lid.union(plug)
# snap bumps: ramp on the bottom, flat retention face on top
for xc in (8, -8):
    for s in (1, -1):
        pts = [(s * 13.2, 10.8), (s * 14.2, 11.6), (s * 13.2, 12.4)]
        bump = cq.Workplane("YZ").polyline(pts).close().extrude(8).translate((xc - 4, 0, 0))
        lid = lid.union(bump)
# antenna window over the +X end of the board (keeps antenna fully clear)
lid = lid.cut(cq.Workplane("XY").box(11.5, 24, 2.5).translate((12.75, 0, 15.25)))

result = base.union(lid)