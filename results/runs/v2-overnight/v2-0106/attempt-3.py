import cadquery as cq
import math

# Rotary encoder knob housing
# Outer body: 24 mm dia x 16 mm tall
# Shaft bore: 7 mm dia (D-shaft), 6.2 mm deep, flat 3 mm wide (chord)
# Hollow housing: 18 mm dia cavity, 1.6 mm top floor, central boss for bore
# 4 mm wiring hole through floor, 10 x 4 mm LED side window
# 12 knurl ribs 2 mm wide on base skirt, 0.5 mm top chamfer

D = 24.0          # outer diameter
H = 16.0          # total height
bore_d = 7.0      # shaft bore diameter (7 mm D-shaft)
bore_depth = 6.2  # bore depth from bottom
flat_w = 3.0      # width of the D-flat (chord length)
cav_d = 18.0      # internal cavity diameter (3 mm wall)
boss_d = 11.0     # central boss carrying the shaft bore
floor_t = 1.6     # thickness of top floor
wire_d = 4.0      # centre wiring hole
win_w = 10.0      # LED window width
win_h = 4.0       # LED window height
win_z = 9.0       # window bottom height
rib_n = 12        # number of knurl ribs
rib_w = 2.0       # rib width (tangential)
rib_h = 8.0       # rib height (base skirt)
rib_out = 0.8     # rib radial protrusion
cham = 0.5        # top edge chamfer

# Main body
body = cq.Workplane("XY").circle(D / 2).extrude(H)

# Hollow out cavity from the bottom, leaving floor_t floor at the top
cavity = cq.Workplane("XY").circle(cav_d / 2).extrude(H - floor_t)
body = body.cut(cavity)

# Central boss hanging from the floor, carries the shaft bore
boss = cq.Workplane("XY").circle(boss_d / 2).extrude(H - floor_t)
body = body.union(boss)

# D-shaped shaft bore: 7 mm circle with a flat whose chord is 3 mm wide
a = math.sqrt((bore_d / 2) ** 2 - (flat_w / 2) ** 2)  # flat distance from axis = sqrt(10)
bore = cq.Workplane("XY").circle(bore_d / 2).extrude(bore_depth)
seg = (cq.Workplane("XY")
       .center((a + 4.0) / 2, 0)
       .box(4.0 - a, 8.0, bore_depth, centered=(True, True, False)))
bore = bore.cut(seg)
body = body.cut(bore)

# LED side window: 10 wide x 4 tall, cut radially through the wall into the cavity
# LED side window: 10 wide x 4 tall, radial annular-sector cut so the side
# faces meet the cavity and outer cylinders at 90 deg (no knife-edge slivers)
wa = math.asin(win_w / 2.0 / (D / 2))  # half-angle giving 10 mm width at r12
r_in = 8.0
r_out = 13.0
win = (cq.Workplane("XY")
       .moveTo(r_in * math.cos(-wa), r_in * math.sin(-wa))
       .lineTo(r_out * math.cos(-wa), r_out * math.sin(-wa))
       .threePointArc((r_out, 0), (r_out * math.cos(wa), r_out * math.sin(wa)))
       .lineTo(r_in * math.cos(wa), r_in * math.sin(wa))
       .threePointArc((r_in, 0), (r_in * math.cos(-wa), r_in * math.sin(-wa)))
       .close()
       .extrude(win_h)
       .translate((0, 0, win_z)))
body = body.cut(win)

# Twelve knurl ribs around the base skirt
for i in range(rib_n):
    rib = (cq.Workplane("XY")
           .box(2.3, rib_w, rib_h, centered=(True, True, False))
           .translate((D / 2 - 1.5 + rib_out, 0, 0))
           .rotate((0, 0, 0), (0, 0, 1), i * 360.0 / rib_n))
    body = body.union(rib)

# Chamfer the top outer edge (full circle at this stage)
body = body.edges(">Z").chamfer(cham)

# 4 mm wiring hole through the 1.6 mm floor
hole = (cq.Workplane("XY")
        .circle(wire_d / 2).extrude(3.0)
        .translate((0, 0, H - floor_t - 0.4)))
body = body.cut(hole)

result = body