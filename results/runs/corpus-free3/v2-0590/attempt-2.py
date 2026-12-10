import cadquery as cq

# Couch-arm caddy: remote tray plus upright phone dock.
# Print with the flat base on the bed and all pockets opening upward.

L = 248.0          # length along the couch arm
W = 120.0          # width across the arm
base_t = 6.0
rim_h = 24.0
wall = 8.0
corner_r = 12.0

# Main tray shell (base + perimeter rim)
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

# Phone dock tower at the left end; the channel opens toward the remote tray.
tower = (
    cq.Workplane("XY")
    .center(-81.0, 0.0)
    .rect(86.0, 30.0)
    .extrude(74.0)
    .edges("|Z")
    .fillet(4.0)
)

# Buttress ribs joining the tower to the side rims
rib_profile = [(10.0, 0.0), (10.0, 50.0), (60.0, 24.0), (60.0, 0.0)]
rib1 = (
    cq.Workplane("YZ")
    .workplane(offset=-112.0)
    .polyline(rib_profile)
    .close()
    .extrude(8.0)
)
rib2 = (
    cq.Workplane("YZ")
    .workplane(offset=-50.0)
    .polyline(rib_profile)
    .close()
    .extrude(8.0)
)

# Open-ended phone channel: 78 mm of supported length, 13 mm wide, 68 mm deep.
phone_slot = (
    cq.Workplane("XY")
    .workplane(offset=6.0)
    .center(-73.0, 0.0)
    .rect(86.0, 13.0)
    .extrude(74.0 - 6.0)
)

# Charging-cable passages: vertical hole and a side exit through the dock wall.
cable_hole = (
    cq.Workplane("XY")
    .center(-77.0, 0.0)
    .circle(6.0)
    .extrude(6.0)
)
side_cable_slot = (
    cq.Workplane("XY")
    .workplane(offset=9.0)
    .center(-77.0, 0.0)
    .rect(12.0, 44.0)
    .extrude(6.0)
)

# Finger notch in the far end rim for lifting out the remote.
finger_notch = (
    cq.Workplane("XY")
    .workplane(offset=8.0)
    .center(120.0, 0.0)
    .rect(24.0, 38.0)
    .extrude(20.0)
)

result = (
    tray.union(tower)
    .union(rib1)
    .union(rib2)
    .cut(phone_slot)
    .cut(cable_hole)
    .cut(side_cable_slot)
    .cut(finger_notch)
)