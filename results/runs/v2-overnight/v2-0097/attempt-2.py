import cadquery as cq

# Raspberry Pi 4 Model B bottom case
# PCB: 85 x 56 mm, mounting holes 58 x 49 mm apart, 3.5 mm from PCB edges
# Wall 2 mm, floor 2 mm, standoffs 5 mm tall (M3 self-tapping, 2.5 mm pilot)
# USB-A + Ethernet edge is the short (-X) wall; cutouts are open-top notches

outer_l, outer_w, wall_h = 91.0, 62.0, 14.0   # outer footprint / wall height
wall = 2.0
floor = 2.0
cav_l, cav_w = outer_l - 2*wall, outer_w - 2*wall   # 87 x 58 cavity

# --- base shell with rounded outer corners ---
case = (
    cq.Workplane("XY")
    .box(outer_l, outer_w, wall_h, centered=(True, True, False))
    .edges("|Z").fillet(3.0)
)

# hollow out the cavity (open top)
case = case.cut(
    cq.Workplane("XY", origin=(0, 0, floor))
    .box(cav_l, cav_w, wall_h, centered=(True, True, False))
)

# --- port cutouts in the -X wall (open-top notches) ---
# PCB top sits at z = floor + 5 (standoff) + 1.6 (PCB) = 8.6; notches start at z=8
zc = 8.0
ztop = wall_h + 1.0
notch_h = ztop - zc

# Ethernet jack: 15.9 wide, centered at y = 10.35
eth = (
    cq.Workplane("XY", origin=(0, 10.35, zc))
    .box(2*wall + 2, 15.9, notch_h, centered=(True, True, False))
    .translate((-outer_l/2 + wall/2, 0, 0))
)
# USB-A port 1: 13.2 wide, centered at y = -20.4
usb1 = (
    cq.Workplane("XY", origin=(0, -20.4, zc))
    .box(2*wall + 2, 13.2, notch_h, centered=(True, True, False))
    .translate((-outer_l/2 + wall/2, 0, 0))
)
# USB-A port 2: 13.2 wide, centered at y = -6.4
usb2 = (
    cq.Workplane("XY", origin=(0, -6.4, zc))
    .box(2*wall + 2, 13.2, notch_h, centered=(True, True, False))
    .translate((-outer_l/2 + wall/2, 0, 0))
)
case = case.cut(eth).cut(usb1).cut(usb2)

# --- standoffs at the Pi mounting holes (58 x 49 pattern) ---
hole_pts = [(x, y) for x in (-29.0, 29.0) for y in (-24.5, 24.5)]
standoffs = (
    cq.Workplane("XY", origin=(0, 0, floor))
    .pushPoints(hole_pts)
    .circle(3.0)          # 6 mm outer diameter
    .extrude(5.0)
)
case = case.union(standoffs)

# pilot holes for M3 screws (2.5 mm dia, blind, 4.5 mm deep from standoff top)
case = case.cut(
    cq.Workplane("XY", origin=(0, 0, floor + 0.5))
    .pushPoints(hole_pts)
    .circle(1.25)
    .extrude(5.0)
)

result = case