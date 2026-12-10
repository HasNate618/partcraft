import cadquery as cq
import math

W = 280.0        # width  (X)
D = 150.0        # base depth (Y)
H = 200.0        # back panel height (Z)
T = 5.0          # wall / plate thickness
WING_D = 30.0    # side wing depth (Y)
RIB_H = 20.0     # rib (slot wall) height above bed
SLOT = 15.0      # slot width, perpendicular to tablet faces
ANG = math.radians(65.0)

c65 = math.cos(ANG)
s65 = math.sin(ANG)

# s(Q) = y*sin65 - z*cos65  -> coordinate normal to the tablet plane
# tablet back face plane passes through the back panel top front corner (145, 200)
s_rear = (D - T) * s65 - H * c65
s_front = s_rear - SLOT

def y_at(s, z):
    """y coordinate of the point on plane s at height z"""
    return (s + z * c65) / s65

# --- rib envelope : solid between (s_front - 12) and (s_rear + 12), z 0..RIB_H
s_out_f = s_front - 12.0
s_out_r = s_rear + 12.0
env_pts = [
    (y_at(s_out_f, 0.0), 0.0),
    (y_at(s_out_r, 0.0), 0.0),
    (y_at(s_out_r, RIB_H), RIB_H),
    (y_at(s_out_f, RIB_H), RIB_H),
]

# --- slot cut : between the two tablet faces, from the deck upward
top_cut = 40.0
floor_z = 4.0
slot_pts = [
    (y_at(s_front, floor_z), floor_z),
    (y_at(s_rear, floor_z), floor_z),
    (y_at(s_rear, top_cut), top_cut),
    (y_at(s_front, top_cut), top_cut),
]

# base plate
result = cq.Workplane("XY").box(W, D, T, centered=(True, False, False))

# back panel
result = result.union(
    cq.Workplane("XY").box(W, T, H, centered=(True, False, False)).translate((0, D - T, 0))
)

# side wings (full height splash returns)
for x in (-W / 2.0, W / 2.0 - T):
    result = result.union(
        cq.Workplane("XY").box(T, WING_D + T, H, centered=(False, False, False))
        .translate((x, D - T - WING_D, 0))
    )

# rib envelope extruded across the width, then slot cut out of it
ribs = (
    cq.Workplane("YZ").polyline(env_pts).close().extrude(W).translate((-W / 2.0, 0, 0))
)
result = result.union(ribs)

slot = (
    cq.Workplane("YZ").polyline(slot_pts).close().extrude(W).translate((-W / 2.0, 0, 0))
)
result = result.cut(slot)

result = result.clean()