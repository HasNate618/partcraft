import cadquery as cq
import math

# Wedge phone stand, all dimensions in mm.
# Phone leans on the sloped face at ~60 deg from the table (comfy viewing angle).
width = 90.0    # stands across the phone width (~75 mm phones fit easily)
depth = 70.0    # front-to-back footprint
height = 120.0  # back of the wedge -> slope angle atan(120/70) = 59.7 deg

# Right-triangle wedge: vertical back at y = depth, slope from front-bottom up to back-top
wedge = (
    cq.Workplane("YZ")
    .polyline([(0, 0), (depth, 0), (depth, height)])
    .close()
    .extrude(width)
    .translate((-width / 2, 0, 0))
)

# Retaining lip along the bottom front edge: phone bottom rests on it,
# so the phone can't slide off the front.
lip_t = 10.0   # lip thickness (front-to-back)
lip_h = 15.0   # lip height above the table
lip = cq.Workplane("XY").box(width, lip_t, lip_h, centered=(True, False, False))

stand = wedge.union(lip)

# Charging-cable notch in the middle of the lip so the phone can charge while docked.
# The cut runs from z=6 up through the lip and out through the sloped face, so it
# never leaves a thin sliver of material above the notch ceiling.
notch_w = 24.0
notch = (
    cq.Workplane("XY")
    .box(notch_w, lip_t + 4, 30.0, centered=(True, True, False))
    .translate((0, lip_t / 2, lip_h - notch_h if False else 6.0))
)
stand = stand.cut(notch)

# (No chamfer on the top back edge: that corner is only ~30 deg acute,
#  so a chamfer there leaves a thin sliver wall. The wedge prints fine as-is.)

result = stand