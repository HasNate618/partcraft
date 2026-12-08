import cadquery as cq
import math

# ---- Parameters (mm) ----
rim_ir      = 47.5          # 95 mm top rim, internal diameter
wall        = 2.0           # funnel wall thickness
ring_h      = 14.0          # retaining ring height inside the rim
ring_ir     = 44.5          # retaining ring inner radius (3 mm inward lip / filter seat)
spout_ir    = 4.5           # 9 mm internal diameter spout
spout_or    = 6.5           # spout outer radius (2 mm wall)
spout_len   = 190.0         # spout length
flange_or   = 64.5          # flat flange outer radius (129 mm dia) to rest on jar rim
flange_t    = 3.0           # flange thickness
slot_w      = 2.5           # vent slot width
slot_h      = 10.0          # vent slot length along the shoulder
n_slots     = 3

tan30 = math.tan(math.radians(30.0))   # 30 deg cone half-angle from axis

# cone runs from rim (z=0) down to the shoulder where bore reaches spout ID
cone_h = (rim_ir - spout_ir) / tan30   # ~74.48 mm
z_sh   = -cone_h                       # shoulder / spout start
z_tip  = z_sh - spout_len              # spout tip

# cone outer wall radius at the flange underside (z = -flange_t)
ro_at_flange = rim_ir + wall - flange_t * tan30

# ---- Closed wall cross-section in the XZ plane (r, z), revolved about Z ----
profile = [
    (ring_ir,          0.0),      # rim top, inner edge of retaining ring
    (ring_ir,         -ring_h),   # retaining ring inner face, 14 mm tall
    (rim_ir - ring_h * tan30, -ring_h),  # ring bottom shelf out to cone wall
    (spout_ir,         z_sh),     # cone inner wall down to shoulder
    (spout_ir,         z_tip),    # spout bore
    (spout_or,         z_tip),    # spout tip face
    (spout_or,         z_sh),     # spout outer wall
    (ro_at_flange,    -flange_t), # cone outer wall up to flange underside
    (flange_or,       -flange_t), # flange underside
    (flange_or,        0.0),      # flange outer edge
    (rim_ir + wall,    0.0),      # rim top face
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---- Three 2.5 mm vent slots through the shoulder ----
z_slot_mid = z_sh + slot_h / 2.0 + 0.5   # slots sit on the shoulder, above the spout
slot = None
for i in range(n_slots):
    b = (
        cq.Workplane("XY")
        .box(25.0, slot_w, slot_h)
        .translate((12.5, 0, z_slot_mid))
        .rotate((0, 0, 0), (0, 0, 1), i * 360.0 / n_slots)
    )
    slot = b if slot is None else slot.union(b)

result = body.cut(slot)