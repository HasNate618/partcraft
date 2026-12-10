import cadquery as cq

# Couch-arm caddy: remote tray plus upright phone dock.
# Print with the flat base on the bed and all pockets opening upward.

L = 270.0          # length along the couch arm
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

# Phone dock tower at the left end
tower = (
    cq.Workplane("XY")
    .center(-87.0, 0.0)
    .rect(96.0, 30.0)
    .extrude(74.0)
    .edges("|Z")
    .fillet(4.0)
)

# Buttress ribs joining the tower to the side rims
rib_profile = [(10.0, 0.0), (10.0, 50.0), (60.0, 24.0), (60.0, 0.0)]
rib1 = (
    cq.Workplane("YZ")
    .workplane(offset=-124.0)
    .polyline(rib_profile)
    .close()
    .extrude(8.0)
)
rib2 = (
    cq.Workplane("YZ")
    .workplane(offset=-58.0)
    .polyline(rib_profile)
    .close()
    .extrude(8.0)
)

# Phone slot: 80 mm long x 13 mm wide x 64 mm deep, closed at both ends.
phone_slot = (
    cq.Workplane("XY")
    .workplane(offset=10.0)
    .center(-87.0, 0.0)
    .rect(80.0, 13.0)
    .extrude(74.0 - 10.0)
)

# Charging-cable passages: vertical centre hole and a side exit through the dock.
cable_hole = (
    cq.Workplane("XY")
    .center(-87.0, 0.0)
    .circle(6.0)
    .extrude(10.0)
)
side_cable_slot = (
    cq.Workplane("XY")
    .workplane(offset=11.0)
    .center(-87.0, 0.0)
    .rect(12.0, 44.0)
    .extrude(6.0)
)

# Finger notch in the far end rim for lifting out the remote.
finger_notch = (
    cq.Workplane("XY")
    .workplane(offset=8.0)
    .center(130.0, 0.0)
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