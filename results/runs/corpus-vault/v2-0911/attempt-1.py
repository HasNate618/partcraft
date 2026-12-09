import cadquery as cq
from cadquery import Vector

# ---------------------------------------------------------------- parameters (mm)
BORE_Z    = 24.0     # shaft axis height above the mounting face
POCKET_D  = 22.3     # bearing seat diameter   (608 bearing = 22 mm OD)
POCKET_DP = 7.6      # bearing seat depth      (608 bearing = 7 mm wide)
SHLD_D    = 20.0     # shoulder that traps the bearing outer race
RISER_T   = 12.0     # riser thickness, along the shaft axis
RISER_W   = 32.0     # riser width
RISER_TOP = 41.0     # overall height
BASE_L    = 48.0
BASE_W    = 36.0
BASE_T    = 6.0
HOLE_X    = 17.0     # half the mounting-hole spacing
M4_CLR    = 4.5      # M4 clearance
CB_D      = 8.4      # counterbore for a socket head screw
CB_DP     = 2.6
SET_D     = 3.6      # self-tapping M4 pilot that locks the outer race

FRONT_X   = -RISER_T / 2.0
SEAT_BACK = FRONT_X + POCKET_DP


def cyl(radius, height, pnt, direction):
    return cq.Workplane(obj=cq.Solid.makeCylinder(
        radius, height, Vector(*pnt), Vector(*direction)))


def cone(r1, r2, height, pnt, direction):
    return cq.Workplane(obj=cq.Solid.makeCone(
        r1, r2, height, Vector(*pnt), Vector(*direction)))


# ---------------------------------------------------------------- base + riser
body = (cq.Workplane("XY")
        .box(BASE_L, BASE_W, BASE_T, centered=(True, True, False))
        .union(cq.Workplane("XY")
               .box(RISER_T, RISER_W, RISER_TOP - BASE_T, centered=(True, True, False))
               .translate((0, 0, BASE_T))))

# concave fillets where the riser meets the base (strength + print quality)
body = body.edges(cq.selectors.BoxSelector((-6.5, -2, 5.5), (6.5, 2, 6.5))).fillet(4.0)
# rounded top of the riser
body = body.faces(">Z").edges().fillet(3.0)
# rounded base corners
body = body.edges(cq.selectors.BoxSelector((-30, -25, 2.0), (30, 25, 4.0))).fillet(2.5)

# ---------------------------------------------------------------- bearing bore
# lead-in chamfer at the pocket mouth
body = body.cut(cone(POCKET_D / 2 + 0.7, POCKET_D / 2, 0.7,
                     (FRONT_X - 0.7, 0, BORE_Z), (1, 0, 0)))
# bearing seat (open at the front face)
body = body.cut(cyl(POCKET_D / 2, POCKET_DP + 1.0,
                    (FRONT_X - 1.0, 0, BORE_Z), (1, 0, 0)))
# shoulder: stops the outer race, shaft passes through
body = body.cut(cyl(SHLD_D / 2, 10.0, (SEAT_BACK, 0, BORE_Z), (1, 0, 0)))
# set screw over the outer race
body = body.cut(cyl(SET_D / 2, 9.0, (0, 0, RISER_TOP + 1.0), (0, 0, -1)))

# ---------------------------------------------------------------- mounting holes
for sx in (-1, 1):
    body = body.cut(cyl(M4_CLR / 2, BASE_T + 2.0, (sx * HOLE_X, 0, -1.0), (0, 0, 1)))
    body = body.cut(cyl(CB_D / 2, CB_DP + 1.0, (sx * HOLE_X, 0, BASE_T - CB_DP), (0, 0, 1)))

result = body