import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W        = 210.0     # overall width  (fits 10"-11" tablets)
D        = 145.0     # base depth
BASE_T   = 6.0       # base plate thickness
ANG      = 65.0      # rest angle from horizontal (steep, for drawing)
L        = 245.0     # length of the inclined back panel
PLATE_T  = 6.0       # back panel thickness
LIP_BACK = 18.5      # y of the lip's rear (tablet contact) face
LIP_T    = 8.0       # lip thickness in y
LIP_H    = 26.0      # lip height from the bed (20 mm above base top)
Y0       = 26.0      # where the incline meets the base top surface
RIB_END  = 70.0      # y where the side rib stops

tanA = math.tan(math.radians(ANG))
ca   = math.cos(math.radians(ANG))
sa   = math.sin(math.radians(ANG))

# ---------------- base plate ----------------
base = (cq.Workplane("XY")
        .rect(W, D)
        .extrude(BASE_T)
        .translate((0, D/2, 0))
        .edges("|Z").fillet(8))

# ---------------- inclined back panel ----------------
# built flat, windows cut, then rotated 65 deg about X and placed
plate = cq.Workplane("XY").rect(W, L).extrude(PLATE_T)

def window(w, l, ycen):
    c = (cq.Workplane("XY").box(w, l, PLATE_T + 4)
         .translate((0, ycen, PLATE_T/2))
         .edges("|Z").fillet(8))
    return c

plate = plate.cut(window(170, 88, -58)).cut(window(170, 88, 58))

# corner (local y=-L/2, z=PLATE_T) is the bottom of the tablet-rest face
y_c = -L/2*ca - PLATE_T*sa
z_c = -L/2*sa + PLATE_T*ca
plate = (plate
         .rotate((0, 0, 0), (1, 0, 0), ANG)
         .translate((0, Y0 - y_c, BASE_T - z_c)))

# ---------------- front lip (tablet bottom stop) ----------------
lip = (cq.Workplane("XY")
       .box(W, LIP_T, LIP_H, centered=(True, False, False))
       .translate((0, LIP_BACK - LIP_T, 0))
       .edges(">Z").fillet(3))

# charging-cable notch through the lip, down to the base top surface
notch = (cq.Workplane("XY").box(18, LIP_T + 10, 34)
         .translate((0, LIP_BACK - LIP_T/2, BASE_T + 15)))
lip = lip.cut(notch)

# ---------------- side ribs ----------------
# hypotenuse runs 3 mm inside the rest face, ending inside the panel
p0y, p0z = Y0 + 3*sa, BASE_T - 3*ca
z_top = p0z + (RIB_END - p0y) * tanA

rib_profile = [(p0y, BASE_T), (RIB_END, BASE_T), (RIB_END, z_top)]
rib_l = (cq.Workplane("YZ").polyline(rib_profile).close()
         .extrude(8).translate((-W/2, 0, 0)))
rib_r = (cq.Workplane("YZ").polyline(rib_profile).close()
         .extrude(8).translate((W/2 - 8, 0, 0)))

# ---------------- assemble ----------------
result = (base.union(lip).union(plate).union(rib_l).union(rib_r))