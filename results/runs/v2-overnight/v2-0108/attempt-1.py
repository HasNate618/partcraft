import cadquery as cq

# Sensor node enclosure, magnet-mounted on steel cabinet
# Body 55 x 38 x 18, 2 mm walls/floor, lid 2 mm thick on a 1 mm lip,
# two 10 x 2 mm magnet recesses in base, 14 mm vent with 5 x 1.5 mm slats,
# two M2 standoffs 5 mm tall, 24 mm apart for a 32 x 18 PCB.

L, W, H = 55.0, 38.0, 18.0
wall = 2.0
floor = 2.0
lid_t = 2.0
lip_h = 1.0
lip_w = 1.5
clr = 0.2  # clearance per side for lid lip in cavity

# ---------------- body ----------------
body = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
body = body.faces(">Z").workplane().rect(L - 2*wall, W - 2*wall).cutBlind(-(H - floor))

# internal bosses under magnet locations so the 2 mm recesses leave 2 mm of material
for x in (-17.0, 17.0):
    body = body.union(cq.Workplane("XY").circle(7.0).extrude(2.0).translate((x, 0, floor)))

# magnet recesses: 10 mm dia x 2 mm deep in the base
for x in (-17.0, 17.0):
    body = body.cut(cq.Workplane("XY").circle(5.0).extrude(2.0).translate((x, 0, 0)))

# M2 standoffs, 5 mm tall, 24 mm spacing (holes 4 mm in from PCB edges of 32x18)
for x in (-12.0, 12.0):
    body = body.union(cq.Workplane("XY").circle(2.25).extrude(5.0).translate((x, 0, floor)))
    body = body.cut(cq.Workplane("XY").circle(0.8).extrude(4.0).translate((x, 0, floor + 1.0)))

# ---------------- lid ----------------
lid = cq.Workplane("XY").box(L, W, lid_t, centered=(True, True, False)).translate((0, 0, H))

# 1 mm lip rim on underside, drops into the cavity with clearance
rim_o = cq.Workplane("XY").rect(L - 2*wall - 2*clr, W - 2*wall - 2*clr).extrude(lip_h)
rim_i = cq.Workplane("XY").rect(L - 2*wall - 2*clr - 2*lip_w, W - 2*wall - 2*clr - 2*lip_w).extrude(lip_h)
lid = lid.union(rim_o.cut(rim_i).translate((0, 0, H - lip_h)))

# 14 mm vent hole through the lid
lid = lid.cut(cq.Workplane("XY").circle(7.0).extrude(lid_t + 2.0).translate((0, 0, H - 1.0)))

# louvered grill: five 1.5 mm slats spanning the vent hole
for i in range(5):
    y = -5.6 + i * 2.8
    slat = cq.Workplane("XY").box(16.0, 1.5, lid_t, centered=(True, True, False)).translate((0, y, H))
    lid = lid.union(slat)

result = body.union(lid)