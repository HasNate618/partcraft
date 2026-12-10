import cadquery as cq
import math

# ---- parameters (mm) ----
W      = 150.0                      # overall width (fits most tablets in portrait)
D      = 125.0                      # base depth (front->back)
Hb     = 75.0                       # height of the back wall
THETA  = 25.0                       # screen angle from the desk (typing angle)
tan_t  = math.tan(math.radians(THETA))
sin_t  = math.sin(math.radians(THETA))
cos_t  = math.cos(math.radians(THETA))

# front lip: rear face is perpendicular to the incline so the tablet's
# bottom edge lies flat against it
y_lip  = 12.0                                   # y where lip rear face meets incline
z_lip  = Hb - (D - y_lip) * tan_t               # height of that point
LIP    = 11.0                                   # lip rear-face length (holds tablets up to 11 mm thick)
lip_top_y = y_lip - LIP * sin_t
lip_top_z = z_lip + LIP * cos_t

pts = [(0.0, 0.0),
       (D, 0.0),
       (D, Hb),
       (y_lip, z_lip),
       (lip_top_y, lip_top_z),
       (0.0, lip_top_z)]

body = (cq.Workplane("YZ")
        .polyline(pts).close()
        .extrude(W)
        .translate((-W / 2.0, 0, 0)))

# rounded top-front edge of the lip
body = (body.edges(cq.selectors.BoxSelector((-W / 2 - 1, -1, lip_top_z - 1.5),
                                            (W / 2 + 1, 1, lip_top_z + 1.5)))
        .fillet(2.0))

# rubber foot recesses on the underside
feet = (cq.Workplane("XY")
        .pushPoints([(-58, 16), (58, 16), (-58, 110), (58, 110)])
        .circle(5.0)
        .extrude(2.5))

result = body.cut(feet)

<｜DSML｜ calls>
<｜DSML｜ invoke name="build">