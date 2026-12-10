import cadquery as cq
import math

# ---- parameters (mm) ----
plate_w, plate_h, plate_t = 44.0, 60.0, 6.0   # back plate
bar_r    = 7.0                                # hook bar radius (14 dia)
reach    = 36.0                               # straight run out from wall
bend_r   = 18.0                               # bend radius of the hook
sweep_deg = 150.0                             # how far the tip curls up
hole_z   = 20.0                               # screw hole spacing

# ---- back plate ----
plate = (
    cq.Workplane("XY")
    .box(plate_w, plate_t, plate_h)
    .translate((0, plate_t / 2.0, 0))
    .edges("|Y").fillet(7.0)
)
plate = (
    plate.faces(">Y").workplane()
    .pushPoints([(0, hole_z), (0, -hole_z)])
    .cskHole(4.6, 9.0, 90)
)

# ---- hook arm path in the YZ plane ----
a0, a1 = -90.0, -90.0 + sweep_deg
cy, cz = reach, bend_r
end = (cy + bend_r * math.cos(math.radians(a1)), cz + bend_r * math.sin(math.radians(a1)))
mid = (cy + bend_r * math.cos(math.radians((a0 + a1) / 2.0)),
       cz + bend_r * math.sin(math.radians((a0 + a1) / 2.0)))

path = (
    cq.Workplane("YZ")
    .moveTo(0, 0)
    .lineTo(reach, 0)
    .threePointArc(mid, end)
)
hook = cq.Workplane("XZ").circle(bar_r).sweep(path)

# tapered collar blending the bar into the plate (stronger, no sharp root)
collar = cq.Solid.makeCone(
    plate_t + 1.0, bar_r, 12.0, cq.Vector(0, plate_t - 1.0, 0), cq.Vector(0, 1, 0)
)
hook = hook.union(collar)

# ---- ball tip ----
tip = cq.Workplane("XY").sphere(bar_r + 1.0).translate((0, end[0], end[1]))

result = plate.union(hook).union(tip).clean()