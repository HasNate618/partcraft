import cadquery as cq
from math import cos, sin, pi

# Hand knob for a seat-post clamp, sized for M6 hardware.
# Print flat on the hex-pocket face (bottom) in PETG/ASA; no supports required.

H = 22.0             # overall hub height
hub_r = 12.0         # central hub radius
lobe_n = 6           # number of grip lobes
lobe_r = 5.5         # grip lobe radius
lobe_pitch = 12.5    # lobe centre distance from axis
lobe_h = 15.0        # grip lobe height

# Central hub with a chamfered top edge.
knob = cq.Workplane("XY").circle(hub_r).extrude(H)
knob = knob.faces(">Z").chamfer(1.8)

# Add the six rounded grip lobes.
for i in range(lobe_n):
    a = 2.0 * pi * i / lobe_n
    x = lobe_pitch * cos(a)
    y = lobe_pitch * sin(a)
    lobe = cq.Workplane("XY").center(x, y).circle(lobe_r).extrude(lobe_h)
    knob = knob.union(lobe)

# M6 clearance hole through the knob.
through_hole = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .circle(3.3)
    .extrude(H + 2.0)
)
knob = knob.cut(through_hole)

# Standard M6 hex pocket, 10.2 mm across flats, from each end.
# The lower pocket captures a nut; the upper pocket can capture an M6
# socket-head cap screw or hex bolt head (10 mm A/F).
hex_af = 10.2
hex_circ_d = hex_af / cos(pi / 6.0)
pocket_depth = 6.5

bottom_pocket = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .polygon(6, hex_circ_d)
    .extrude(pocket_depth + 1.0)
)
knob = knob.cut(bottom_pocket)

top_pocket = (
    cq.Workplane("XY")
    .workplane(offset=H - pocket_depth)
    .polygon(6, hex_circ_d)
    .extrude(pocket_depth + 0.5)
)
knob = knob.cut(top_pocket)

result = knob