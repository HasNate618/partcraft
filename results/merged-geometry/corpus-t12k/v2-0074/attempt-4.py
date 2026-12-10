import cadquery as cq
from math import sin, cos, radians

# ---------------- dimensions (mm) ----------------
W      = 40.0     # width across the part
T      = 5.0      # plate thickness
H      = 100.0    # overall height
PANEL  = 25.0     # cubicle panel thickness to grip
CLR    = 0.6      # throat clearance so it drops onto a real panel
TH     = PANEL + CLR      # throat depth behind the panel front face
LEG    = 30.0     # length of the back down-hook leg
ROD    = 8.0      # coat-hook rod diameter
r      = ROD / 2.0
ZHOOK  = 38.0     # coat hook centreline height
YFWD   = 47.0     # straight arm length measured from the panel front face
BENDR  = 14.0     # up-turn radius
BENDA  = 105.0    # up-turn angle (past vertical -> tip leans back 15 deg)
TIPL   = 18.0     # straight tip length

ZTOP = H - T              # panel top bears here (95)
ZLEG = ZTOP - LEG         # toe of the back down-hook leg (65)

# ---------------- main plate body ----------------
# panel front face = y0 ; +y into the room ; +z up
pts = [(0, 0),
       (0, ZTOP),
       (-TH, ZTOP),
       (-TH, ZLEG),
       (-TH - T, ZLEG),
       (-TH - T, H),
       (T, H),
       (T, 0)]

body = (cq.Workplane("YZ")
        .polyline(pts).close()
        .extrude(W)
        .translate(cq.Vector(-W / 2.0, 0, 0)))

# soften the outer corners: top of the bridge, bottom of the plate, toe of the down-hook
body = body.edges("|X").filter(lambda e: e.Center().z > H - 0.5).fillet(2.0)
body = body.edges("|X").filter(lambda e: e.Center().z < 0.5).fillet(2.0)
body = body.edges("|X").filter(lambda e: abs(e.Center().y + TH + T) < 0.3
                                        and abs(e.Center().z - ZLEG) < 0.3).fillet(2.0)

# ---------------- coat hook: one swept rod ----------------
cz    = ZHOOK + BENDR                       # bend centre z (52)
a_mid = radians(-90.0 + BENDA / 2.0)        # -37.5 deg
a_end = radians(-90.0 + BENDA)              # +15 deg
p_mid = (YFWD + BENDR * cos(a_mid), cz + BENDR * sin(a_mid))
p_end = (YFWD + BENDR * cos(a_end), cz + BENDR * sin(a_end))
tx, tz = -sin(a_end), cos(a_end)            # tangent at end of the bend
p_tip = (p_end[0] + tx * TIPL, p_end[1] + tz * TIPL)

path = (cq.Workplane("YZ")
        .moveTo(-1.0, ZHOOK)                # start inside the plate
        .lineTo(YFWD, ZHOOK)
        .threePointArc(p_mid, p_end)
        .lineTo(p_tip)
        .wire())

prof = cq.Plane(origin=(0, -1.0, ZHOOK), xDir=(1, 0, 0), normal=(0, 1, 0))
hook = cq.Workplane(prof).circle(r).sweep(path, isFrenet=True, makeSolid=True)

# tapered root flare buried into the front plate
flare = cq.Solid.makeCone(12.0, r, 11.0, cq.Vector(0, 1.0, ZHOOK), cq.Vector(0, 1, 0))

result = (body
          .union(cq.Workplane(obj=flare))
          .union(hook)
          .clean())