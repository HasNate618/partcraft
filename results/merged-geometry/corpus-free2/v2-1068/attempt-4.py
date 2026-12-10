import cadquery as cq
import math

# ---------------- parameters ----------------
pitch = 1.5
r_maj = 5.0
r_min = r_maj - 1.0825 * pitch / 2.0      # ~4.188 internal crest
r_pitch = r_maj - 0.649519 * pitch / 2.0  # ~4.513
t30 = math.tan(math.radians(30.0))

boss_d = 17.0
boss_h = 16.0
th_root = 6.0
th_tip = 3.0
root_fillet = 2.5

# ---------------- boss ----------------
part = cq.Workplane("XY").circle(boss_d / 2.0).extrude(boss_h)

# ---------------- wing plate profile (XZ plane) ----------------
tip_c = (22.5, 17.0)
tip_r = 5.0

A1 = (-0.5, 5.0)     # root bottom (past centre so halves overlap)
A2 = (-0.5, 19.0)    # root top

d1 = math.hypot(tip_c[0] - A1[0], tip_c[1] - A1[1])
ang1 = math.atan2(tip_c[1] - A1[1], tip_c[0] - A1[0]) - math.asin(tip_r / d1)
L1 = math.sqrt(d1 * d1 - tip_r * tip_r)
T1 = (A1[0] + L1 * math.cos(ang1), A1[1] + L1 * math.sin(ang1))

d2 = math.hypot(tip_c[0] - A2[0], tip_c[1] - A2[1])
ang2 = math.atan2(tip_c[1] - A2[1], tip_c[0] - A2[0]) + math.asin(tip_r / d2)
L2 = math.sqrt(d2 * d2 - tip_r * tip_r)
T2 = (A2[0] + L2 * math.cos(ang2), A2[1] + L2 * math.sin(ang2))

a1 = math.atan2(T1[1] - tip_c[1], T1[0] - tip_c[0])
a2 = math.atan2(T2[1] - tip_c[1], T2[0] - tip_c[0])
am = 0.5 * (a1 + a2)
MID = (tip_c[0] + tip_r * math.cos(am), tip_c[1] + tip_r * math.sin(am))

prof = (cq.Workplane("XZ")
        .moveTo(*A1).lineTo(*T1)
        .threePointArc(MID, T2)
        .lineTo(*A2).close())

plate = prof.extrude(th_root / 2.0, both=True)

# taper wedge: 6 thick at root -> 3 at tips
hw0 = th_root / 2.0
hw1 = th_tip / 2.0
xr = boss_d / 2.0
xt = 27.5
wedge_pts = [
    (-xt - 5.0, -hw1), (-xr, -hw0), (xr, -hw0), (xt + 5.0, -hw1),
    (xt + 5.0, hw1), (xr, hw0), (-xr, hw0), (-xt - 5.0, hw1),
]
wedge = (cq.Workplane("XY").polyline(wedge_pts).close()
         .extrude(boss_h + 20.0, both=False).translate((0, 0, -5.0)))

wing_r = plate.intersect(wedge)
wing_l = wing_r.mirror("YZ")

part = part.union(wing_r).union(wing_l).clean()

# ---------------- root fillet ----------------
solid = part.val()
to_fillet = []
for e in solid.Edges():
    vs = e.Vertices()
    if len(vs) < 2:
        continue
    rs = [math.hypot(v.Center().x, v.Center().y) for v in vs]
    zs = [v.Center().z for v in vs]
    if min(rs) > 8.3 and 0.5 < min(zs) < 15.9:
        to_fillet.append(e)
try:
    solid = solid.fillet(root_fillet, to_fillet)
except AttributeError:
    from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
    mk = BRepFilletAPI_MakeFillet(solid.wrapped)
    for e in to_fillet:
        mk.Add(root_fillet, e.wrapped)
    mk.Build()
    solid = cq.Solid(mk.Shape())
part = cq.Workplane(obj=solid)

# ---------------- bore + M10x1.5 internal thread ----------------
part = part.cut(cq.Workplane("XY").circle(r_min).extrude(boss_h + 4.0).translate((0, 0, -2.0)))

def gw(r):
    return pitch / 2.0 + 2.0 * (r - r_pitch) * t30

ri = 4.12
tp = (cq.Workplane("XZ")
      .moveTo(ri, -gw(ri) / 2.0)
      .lineTo(r_maj, -gw(r_maj) / 2.0)
      .lineTo(r_maj, gw(r_maj) / 2.0)
      .lineTo(ri, gw(ri) / 2.0)
      .close())

helix = cq.Wire.makeHelix(pitch=pitch, height=boss_h + 3.0, radius=r_pitch,
                          center=(0, 0, -1.5))
thread = tp.sweep(helix, makeSolid=True, isFrenet=True)
part = part.cut(thread)

result = part.clean()