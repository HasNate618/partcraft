import cadquery as cq

# Couch-arm caddy: long remote tray plus upright phone dock.
# Printed flat-side down; every pocket opens upward and all walls are vertical.

L = 248.0
W = 120.0
base_t = 6.0
rim_h = 24.0
wall = 8.0
corner_r = 12.0

# Tray shell: 6 mm floor and an 18 mm deep perimeter rim.
outer = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(rim_h)
    .edges("|Z")
    .fillet(corner_r)
)
inner = (
    cq.Workplane("XY")
    .workplane(offset=base_t)
    .rect(L - 2 * wall, W - 2 * wall)
    .extrude(rim_h - base_t)
    .edges("|Z")
    .fillet(corner_r - wall)
)
tray = outer.cut(inner)

# Full-width, 74 mm-tall phone dock across the left end.
dock = (
    cq.Workplane("XY")
    .center(-107.0, 0.0)
    .rect(34.0, 108.0)
    .extrude(74.0)
    .edges("|Z")
    .fillet(4.0)
)

# 13 x 80 mm phone channel, 68 mm deep, with rounded internal corners.
phone_slot = (
    cq.Workplane("XY")
    .workplane(offset=6.0)
    .center(-107.0, 0.0)
    .rect(13.0, 80.0)
    .extrude(68.0)
    .edges("|Z")
    .fillet(3.0)
)

# Slightly wider lead-in at the top of the phone slot.
phone_lead_in = (
    cq.Workplane("XY")
    .workplane(offset=68.0)
    .center(-107.0, 0.0)
    .rect(19.0, 86.0)
    .extrude(8.0)
)

# Charging cable: a vertical pass-through and a side exit through the end wall.
cable_hole = (
    cq.Workplane("XY")
    .center(-107.0, 0.0)
    .circle(5.0)
    .extrude(base_t)
)
side_cable_hole = (
    cq.Workplane("YZ")
    .workplane(offset=-130.0)
    .center(0.0, 12.0)
    .circle(6.0)
    .extrude(24.0)
)

# Finger notch in the far end rim, for lifting out a remote.
finger_notch = (
    cq.Workplane("XY")
    .workplane(offset=8.0)
    .center(120.0, 0.0)
    .rect(24.0, 38.0)
    .extrude(20.0)
)

result = (
    tray.union(dock)
    .cut(phone_slot)
    .cut(phone_lead_in)
    .cut(cable_hole)
    .cut(side_cable_hole)
    .cut(finger_notch)
)