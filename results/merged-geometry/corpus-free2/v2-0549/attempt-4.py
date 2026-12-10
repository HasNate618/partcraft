import cadquery as cq
import math

W = 240.0        # diagnostic width
D = 150.0
H = 200.0
T = 5.0
WING_D = 30.0
RIB_H = 20.0
SLOT = 15.0
ANG = math.radians(65.0)

c65 = math.cos(ANG)
s65 = math.sin(ANG)

s_rear = (D - T) * s65 - H * c65
s_front = s_rear - SLOT

def y_at(s, z):
    return (s + z * c65) / s65

s_out_f = s_front - 12.0
s_out_r = s_rear + 12.0
env_pts = [
    (y_at(s_out_f, 0.0), 0.0),
    (y_at(s_out_r, 0.0), 0.0),
    (y_at(s_out_r, RIB_H), RIB_H),
    (y_at(s_out_f, RIB_H), RIB_H),
]
top_cut = 40.0
floor_z = 4.0
slot_pts = [
    (y_at(s_front, floor_z), floor_z),
    (y_at(s_rear, floor_z), floor_z),
    (y_at(s_rear, top_cut), top_cut),
    (y_at(s_front, top_cut), top_cut),
]

result = cq.Workplane("XY").box(W, D, T, centered=(True, False, False))
result = result.union(
    cq.Workplane("XY").box(W, T, H, centered=(True, False, False)).translate((0, D - T, 0))
)
for x in (-W / 2.0, W / 2.0 - T):
    result = result.union(
        cq.Workplane("XY").box(T, WING_D + T, H, centered=(False, False, False))
        .translate((x, D - T - WING_D, 0))
    )
ribs = (
    cq.Workplane("YZ").polyline(env_pts).close().extrude(W).translate((-W / 2.0, 0, 0))
)
result = result.union(ribs)
slot = (
    cq.Workplane("YZ").polyline(slot_pts).close().extrude(W).translate((-W / 2.0, 0, 0))
)
result = result.cut(slot)
result = result.clean()