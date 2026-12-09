import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
HEX_AF       = 13.3    # hex socket across-flats -> slip fit over an M8 hex head (13 mm A/F)
SOCKET_DEPTH = 11.0    # socket depth (hex head is ~5.5 mm tall, plenty of engagement)
LEAD_BOT_R   = 10.5    # socket mouth lead-in chamfer, bottom radius
LEAD_TOP_R   = 7.9
LEAD_TOP_Z   = 3.0
HUB_R        = 14.0    # hub outside radius
HUB_H        = 24.0    # hub height (also overall height)
CHAM         = 2.0     # top rim chamfer of the hub
ARM_H        = 13.0    # lever plate thickness
ARM_LEN      = 78.0    # hub axis -> centre of the round lever end
ARM_END_R    = 10.0    # round end radius (plan view)
ARM_HW_ROOT  = 12.0    # arm half width at the root
ARM_HW_END   = 10.0    # arm half width at the end circle
GROOVE_R     = 2.6     # grip groove radius
GROOVE_XS    = (52.0, 59.0, 66.0, 73.0)

# ---------------- hub (cylinder with chamfered top rim) ----------------
hub = (
    cq.Workplane("XY")
    .circle(HUB_R)
    .workplane(offset=HUB_H - CHAM)
    .circle(HUB_R)
    .workplane(offset=CHAM)
    .circle(HUB_R - CHAM)
    .loft(ruled=True)
)

# ---------------- lever arm ----------------
arm = (
    cq.Workplane("XY")
    .polyline([(0.0, -ARM_HW_ROOT), (ARM_LEN, -ARM_HW_END),
               (ARM_LEN, ARM_HW_END), (0.0, ARM_HW_ROOT)])
    .close()
    .extrude(ARM_H)
)
arm = arm.union(
    cq.Workplane("XY").center(ARM_LEN, 0.0).circle(ARM_END_R).extrude(ARM_H)
)

part = hub.union(arm)

# ---------------- grip grooves across the top of the lever ----------------
for x in GROOVE_XS:
    groove = (
        cq.Workplane("XZ")
        .center(x, ARM_H)
        .circle(GROOVE_R)
        .extrude(30.0, both=True)
    )
    part = part.cut(groove)

# ---------------- hex socket + lead-in ----------------
hex_d = HEX_AF / math.cos(math.radians(30.0))   # circumscribed diameter for 13.3 A/F
socket = cq.Workplane("XY").polygon(6, hex_d).extrude(SOCKET_DEPTH)
lead = (
    cq.Workplane("XY")
    .circle(LEAD_BOT_R)
    .workplane(offset=LEAD_TOP_Z)
    .circle(LEAD_TOP_R)
    .loft(ruled=True)
)
part = part.cut(socket).cut(lead)

result = part