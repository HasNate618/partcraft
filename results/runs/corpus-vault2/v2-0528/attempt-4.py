import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
TILT      = 15.0     # back-lean of the phones, degrees from vertical
W         = 190.0    # overall width  (Y)
SLOT_W    = 12.0     # phone slot width (X) - fits phones with slim cases
ZF        = 10.0     # z of the slot floor
ZL        = 30.0     # z of the lip top (front retainer height)
H         = 70.0     # overall stand height
LIP_T     = 9.0      # lip thickness measured at its top
WALL_T    = 7.0      # back wall thickness (perpendicular)
BASE_D    = 42.0     # base depth (X)
RIB_T     = 8.0      # divider rib thickness (Y)
RIB_PROUD = 8.0      # rib protrusion from the back wall

t = math.tan(math.radians(TILT))
c = math.cos(math.radians(TILT))
s = math.sin(math.radians(TILT))

lip_x_at_floor   = LIP_T - (ZL - ZF) * t               # 3.641
back_in_at_floor = lip_x_at_floor + SLOT_W             # 15.641
back_in_at_top   = back_in_at_floor + (H - ZF) * t     # 31.72
dx               = WALL_T / c                          # 7.247
back_out_at_floor = back_in_at_floor + dx
back_out_at_top   = back_in_at_top + dx

# ---------------- side profile ----------------
profile = [
    (0.0, 0.0),
    (BASE_D, 0.0),
    (BASE_D, ZF),
    (back_out_at_floor, ZF),
    (back_out_at_top, H),
    (back_in_at_top, H),
    (back_in_at_floor, ZF),
    (lip_x_at_floor, ZF),
    (LIP_T, ZL),
    (0.0, ZL),
]

body = cq.Workplane("XZ").polyline(profile).close().extrude(-W)

# ---------------- central divider rib ----------------
ox = back_in_at_floor + RIB_PROUD * (-c)
oz = ZF + RIB_PROUD * s
rib_bot_x = ox - (oz - ZF) / c * s
rib_top_x = ox + (H - oz) / c * s

rib_profile = [
    (22.0, ZF),
    (36.0, H),
    (rib_top_x, H),
    (rib_bot_x, ZF),
]
rib = (cq.Workplane("XZ").polyline(rib_profile).close()
       .extrude(-RIB_T)
       .translate((0, (W - RIB_T) / 2.0, 0)))

result = body.union(rib)

# ---------------- cable exit channels ----------------
for cy in (45.5, 144.5):
    ch = cq.Workplane("XY").box(13.0, 14.0, 7.0).translate((5.0, cy, 6.5))
    result = result.cut(ch)

result = result.edges("|Z").fillet(3.0)

result = result.clean()