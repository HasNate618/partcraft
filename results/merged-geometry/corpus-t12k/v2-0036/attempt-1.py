import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
plate_dia = 50.0
plate_t = 5.0
plate_r = plate_dia / 2.0
rod_d = 7.0
rod_r = rod_d / 2.0
ball_d = 10.0
ball_r = ball_d / 2.0
reach = 55.0          # forward projection measured from plate front face
screw_dia = 5.0
screw_r = screw_dia / 2.0
screw_z = 18.0        # screw hole position on the plate (top)

bend_r = 15.0
y1 = 40.0             # end of straight run / start of bend
h_up = 8.0            # short straight after the bend
# ball centre sits at y = y1 + bend_r = 55, so front face reach = 55 = 60 - 5
# max forward extent = 55 + 5 = 60 (= 55 in front of the plate face)

# ---------------- back plate (disc, axis along Y) ----------------
plate = cq.Workplane("XZ", origin=(0, plate_t, 0)).circle(plate_r).extrude(plate_t)

# ---------------- hook body ----------------
# straight run, axis +Y, starts embedded inside the plate
rod_straight = (
    cq.Workplane("XY").circle(rod_r).extrude(y1 - 1.0)
    .rotate((0, 0, 0), (1, 0, 0), -90)
    .translate((0, 1.0, 0))
)

# quarter torus bend: revolve the rod section about +X through (0, y1, bend_r)
profile = (
    cq.Workplane("XZ")
    .workplane(offset=-y1)          # plane y = y1
    .circle(rod_r)
)
bend = profile.revolve(90, (0, y1, bend_r), (1, y1, bend_r))

# short vertical run after the bend
rise = (
    cq.Workplane("XY")
    .workplane(offset=bend_r)
    .center(0, y1 + bend_r)
    .circle(rod_r)
    .extrude(h_up)
)

# ball tip, centred on the end of the vertical run
ball = cq.Workplane("XY").workplane(offset=bend_r + h_up).center(0, y1 + bend_r).sphere(ball_r)

# blended fillet ring where the rod meets the plate front face
fr = 2.0                                   # blend radius
corner_r = rod_r + fr
arc_mid = (plate_t + fr - fr / math.sqrt(2), corner_r - fr / math.sqrt(2))
fillet_wire = (
    cq.Workplane("YZ")
    .moveTo(plate_t, rod_r)
    .lineTo(plate_t + fr, rod_r)
    .threePointArc(arc_mid, (plate_t, corner_r))
    .close()
)
fillet_ring = fillet_wire.revolve(360, (0, 0, 0), (0, 1, 0))

hook = rod_straight.union(bend).union(rise).union(ball).union(fillet_ring)
part = plate.union(hook)

# ---------------- screw hole ----------------
hole = (
    cq.Workplane("XZ", origin=(0, plate_t + 2.0, screw_z))
    .circle(screw_r)
    .extrude(plate_t + 4.0)
)
result = part.cut(hole)