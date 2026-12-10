import cadquery as cq

T = 5.0            # thickness throughout
PLATE_W = 34.0     # back plate width (chosen)
PLATE_H = 60.0     # back plate height
BOSS_R = 12.5      # 25 mm dia boss
BOSS_H = 8.0       # boss projection from plate face
ARM_W = 16.0       # hook arm width
REACH = 30.0       # forward projection from plate front face
LIP_H = 12.0       # upturned lip height
BEND_R = 4.0       # inner bend radius

y0 = T                 # plate front face
y1 = T + REACH         # 35 -> hook tip
ztop = LIP_H - T / 2   # 9.5 -> top of upturned lip


def box(x0, x1, ya, yb, z0, z1):
    return cq.Solid.makeBox(x1 - x0, yb - ya, z1 - z0, cq.Vector(x0, ya, z0))


# --- back plate: Y 0..5, 60 tall, 34 wide
plate = box(-PLATE_W / 2, PLATE_W / 2, 0, T, -PLATE_H / 2, PLATE_H / 2)

# --- mounting boss: 25 mm dia, 8 mm proud of the plate
boss = cq.Solid.makeCylinder(BOSS_R, BOSS_H, cq.Vector(0, T, 0), cq.Vector(0, 1, 0))

# --- hook arm + upturned lip as one smooth L profile (YZ plane, extruded in X)
cx = y1 - T - BEND_R            # 26
cz = T / 2 + BEND_R             # 6.5
mx = cx + BEND_R * 0.70711
mz = cz - BEND_R * 0.70711

arm = (
    cq.Workplane("YZ")
    .moveTo(y0, -T / 2)
    .lineTo(y1, -T / 2)
    .lineTo(y1, ztop)
    .lineTo(y1 - T, ztop)
    .lineTo(y1 - T, T / 2 + BEND_R)
    .threePointArc((mx, mz), (cx, T / 2))
    .lineTo(y0, T / 2)
    .close()
    .extrude(ARM_W / 2, both=True)
)

body = plate.fuse(boss).fuse(arm.val()).clean()
wp = cq.Workplane("XY").add(body).clean()

# all edges filleted
wp = wp.fillet(1.5, wp.edges())

# two 4 mm screw holes, 40 mm apart vertically, through the plate
cut1 = cq.Solid.makeCylinder(2.0, 12.0, cq.Vector(0, -3, -20), cq.Vector(0, 1, 0))
cut2 = cq.Solid.makeCylinder(2.0, 12.0, cq.Vector(0, -3, 20), cq.Vector(0, 1, 0))
cutter = cq.Workplane("XY").add(cut1).union(cut2)

result = wp.cut(cutter).val()