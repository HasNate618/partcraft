import cadquery as cq
from cadquery import Vector

# ---------------- dimensions (mm) ----------------
plate_r   = 25.0          # 50 mm backplate
plate_t   = 5.0
rod_r     = 3.5           # 7 mm hook body
ball_r    = 5.0           # 10 mm ball tip
bend_R    = 15.0          # bend centreline radius
y1        = 40.0          # bend starts here
y_end     = y1 + bend_R   # 55 -> ball centre, so 60 mm total forward from wall
h_up      = 8.0           # short straight above the bend
screw_r   = 2.5           # 5 mm screw hole
screw_z   = 18.0

# ---------------- back plate (disc, axis = Y) ----------------
plate = cq.Workplane("XZ", origin=(0, plate_t, 0)).circle(plate_r).extrude(plate_t)

# ---------------- straight shank ----------------
shank = (
    cq.Workplane("XY").circle(rod_r).extrude(y1 - 0.5)
    .rotate((0, 0, 0), (1, 0, 0), -90)
    .translate((0, 0.5, 0))
)

# ---------------- 90 deg bend: full torus trimmed to the quarter ----------------
tor = cq.Workplane(obj=cq.Solid.makeTorus(bend_R, rod_r,
                                          Vector(0, y1, bend_R), Vector(1, 0, 0)))
cut_y = cq.Workplane("XY").box(400, 300, 400).translate((0, y1 - 150, 0))     # remove y < y1
cut_z = cq.Workplane("XY").box(400, 400, 300).translate((0, 0, bend_R + 150)) # remove z > bend_R
bend = tor.cut(cut_y).cut(cut_z)

# ---------------- short vertical run + ball ----------------
rise = (cq.Workplane("XY").workplane(offset=bend_R)
        .center(0, y_end).circle(rod_r).extrude(h_up))
ball = (cq.Workplane("XY").workplane(offset=bend_R + h_up)
        .center(0, y_end).sphere(ball_r))

hook = shank.union(bend).union(rise).union(ball)
part = plate.union(hook)


# ---------------- smooth blend where the shank leaves the plate ----------------
class ShankJunction(cq.selectors.Selector):
    """The circular edge where the round shank meets the plate front face."""

    def filter(self, objectList):
        found = []
        for e in objectList:
            if e.geomType() != "CIRCLE":
                continue
            c = e.Center()
            bb = e.BoundingBox()
            if (abs(c.y - plate_t) < 1e-3
                    and abs(c.x) < 1e-3 and abs(c.z) < 1e-3
                    and abs(bb.xlen - 2 * rod_r) < 1e-3):
                found.append(e)
        return found


part = part.edges(ShankJunction()).fillet(2.0)

# ---------------- screw hole at the top ----------------
hole = (cq.Workplane("XZ", origin=(0, plate_t + 2.0, screw_z))
        .circle(screw_r).extrude(plate_t + 4.0))
result = part.cut(hole)