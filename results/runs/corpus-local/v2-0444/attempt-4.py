import cadquery as cq

def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))

# ---------------- parameters (mm) ----------------
W        = 200.0   # overall width / footprint
BASE_D   = 95.0    # base depth
BASE_H   = 30.0    # base height
WALL     = 5.0     # wall thickness
FLOOR    = 3.0     # base floor thickness
LIP_H    = 10.0    # retaining lip height above base top
PLATE_T  = 5.0     # back plate thickness
PLATE_L  = 140.0   # back plate length along its slope
ANG      = 65.0    # back plate angle from horizontal
TAB_T    = 8.0     # tablet thickness
CLR      = 0.4     # clearance so the tablet drops in freely
ROT      = -(90.0 - ANG)   # -25 deg about X

# ---------------- outer body: rounded base + front retaining lip ----------------
def rounded_profile(z0, z1):
    sk = cq.Sketch().rect(W, BASE_D).vertices().fillet(10.0)
    return (cq.Workplane("XY").placeSketch(sk)
            .extrude(z1 - z0).translate((0.0, BASE_D / 2.0, z0)))

base = rounded_profile(0.0, BASE_H)
lip = rounded_profile(BASE_H, BASE_H + LIP_H).intersect(
        box(-W, W, -5.0, WALL, BASE_H - 1.0, BASE_H + LIP_H + 1.0))
body = base.union(lip)

# ---------------- angled back plate ----------------
# slab: local Y 0..5 (thickness), Z -10..140 (length); rotated so its long axis
# runs up-and-back at 65 deg, front face passing through the tablet's back face
plate = (cq.Workplane("XY")
         .box(W, PLATE_T, PLATE_L + 10.0, centered=False)
         .translate((-W/2, 0.0, -10.0))
         .rotate((0, 0, 0), (1, 0, 0), ROT)
         .translate((0.0, WALL + TAB_T + CLR, BASE_H)))
body = body.union(plate)

# ---------------- hollow weighted base (open top, 3 mm floor, 5 mm walls) ----
cavity = box(-W/2 + WALL, W/2 - WALL, 20.0, BASE_D - WALL, FLOOR, BASE_H)
body = body.cut(cavity)

# ---------------- two 6 mm cable slots through the rear wall ----------------
for xc in (-40.0, 40.0):
    body = body.cut(box(xc - 3.0, xc + 3.0,
                        BASE_D - WALL - 1.0, BASE_D + 1.0,
                        17.0 - 7.5, 17.0 + 7.5))

result = body