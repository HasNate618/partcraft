import cadquery as cq
from math import sin, cos, radians

# ---------------- parameters (mm) ----------------
W         = 230.0   # overall width
BASE_D    = 140.0   # base plate depth
BASE_T    = 15.0    # base plate thickness
PANEL_H   = 180.0   # back panel height (measured along the panel)
PANEL_T   = 4.0     # back panel thickness
TILT      = 15.0    # back panel rake from vertical (deg)
LEDGE_D   = 30.0    # book ledge depth
LEDGE_H   = 10.0    # book ledge height
SEAT_Y    = 100.0   # y where panel front face meets top of base plate
ARM_D     = 5.0     # arm rod diameter
ARM_REACH = 60.0    # straight reach of arm forward of panel face
ARM_X     = 75.0    # arm centre offset from mid-plane
ARM_TOP_T = 165.0   # arm axis distance up the panel (along its plane)
CURL_R    = 7.5     # curl centreline radius
EMBED     = 5.0     # how deep panel / ledge sink into base plate

t  = radians(TILT)
uy, uz = sin(t), cos(t)     # panel "up" direction in the Y-Z plane
by, bz = cos(t), -sin(t)    # panel thickness direction (backwards)

# ---- base plate ----
base = cq.Workplane("XY").box(W, BASE_D, BASE_T, centered=(True, False, False))

# ---- book ledge (front lip), sunk 5 mm into the plate ----
ledge = (cq.Workplane("XY")
         .box(W, LEDGE_D, LEDGE_H + EMBED, centered=(True, False, False))
         .translate((0, 0, BASE_T - EMBED)))

# ---- back panel (tilted slab, extruded across the width) ----
fb = (SEAT_Y - uy * EMBED, BASE_T - uz * EMBED)          # front face, bottom (buried)
ft = (fb[0] + uy * (PANEL_H + EMBED), fb[1] + uz * (PANEL_H + EMBED))  # front face, top
pts = [fb, ft,
       (ft[0] + by * PANEL_T, ft[1] + bz * PANEL_T),
       (fb[0] + by * PANEL_T, fb[1] + bz * PANEL_T)]
panel = (cq.Workplane("YZ").polyline(pts).close()
         .extrude(W).translate((-W / 2, 0, 0)))

# ---- page-holding arms: straight rod + 180 deg curled tip ----
def arm(xc):
    yh = SEAT_Y + uy * ARM_TOP_T        # panel front face y at arm height
    zh = BASE_T + uz * ARM_TOP_T        # arm axis height
    ya = yh - ARM_REACH                 # y where the curl starts
    ys = yh + 3.0                       # start buried inside the panel
    rod = (cq.Workplane(cq.Plane(origin=(xc, ys, zh),
                                 xDir=(1, 0, 0), normal=(0, -1, 0)))
           .circle(ARM_D / 2)
           .extrude(ys - ya + 0.2))
    curl = (cq.Workplane(cq.Plane(origin=(0, ya, 0),
                                  xDir=(1, 0, 0), normal=(0, -1, 0)))
            .moveTo(xc, zh)
            .circle(ARM_D / 2)
            .revolve(180, (0, zh - CURL_R), (10, zh - CURL_R)))
    return rod.union(curl)

result = (base.union(ledge)
              .union(panel)
              .union(arm(ARM_X))
              .union(arm(-ARM_X)))