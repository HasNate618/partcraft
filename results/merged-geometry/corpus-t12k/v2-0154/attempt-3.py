import cadquery as cq

# ---------------------------------------------------------------
# Over-the-rim bath sponge holder
#   coordinates: x = along the tub rim, y = into the tub,
#                z = up (print orientation: basket floor on the bed)
# ---------------------------------------------------------------
T      = 5.0     # wall / floor thickness
W      = 120.0   # outer width  (x)
D      = 82.0    # outer depth  (y)  y=0 is the tub inner wall face
H      = 45.0    # basket wall height
SLOT   = 30.0    # rim gap between back panel and outer leg
ARM_Z  = 78.0    # underside of the over-rim arm
ARM_T  = 6.0     # arm thickness

# ---- basket shell -------------------------------------------
body = cq.Workplane("XY").box(W, D, H, centered=False)          # 0..W, 0..D, 0..H
cav  = (cq.Workplane("XY")
        .box(W + 2, D - 2 * T, H + 20, centered=False)
        .translate((-1.0, T, T)))
body = body.cut(cav)                                            # 5 mm walls + 5 mm floor

# ---- back spine (runs up the inside of the tub wall) --------
spine = cq.Workplane("XY").box(W, T, ARM_Z + ARM_T, centered=False)
body  = body.union(spine)

# ---- arm that lies on top of the rim ------------------------
arm = (cq.Workplane("XY")
       .box(W, SLOT + T, ARM_T, centered=False)
       .translate((0.0, -SLOT, ARM_Z)))                          # y -30..+5, z 78..84
body = body.union(arm)

# ---- outer leg hanging down the outside of the tub ----------
leg = (cq.Workplane("XY")
       .box(W, T + 1, ARM_Z + ARM_T - 50.0, centered=False)
       .translate((0.0, -SLOT - T, 50.0)))                       # y -35..-29, z 50..84
body = body.union(leg)

# ---- drainage holes -----------------------------------------
holes = []
# floor
for x in (20.0, 40.0, 60.0, 80.0, 100.0):
    for y in (22.0, 42.0, 62.0):
        holes.append(cq.Solid.makeCylinder(3.5, 12.0,
                    cq.Vector(x, y, -1.0), cq.Vector(0, 0, 1)))
# front wall  (y 77..82)
for x in (20.0, 40.0, 60.0, 80.0, 100.0):
    holes.append(cq.Solid.makeCylinder(4.0, 11.0,
                cq.Vector(x, 74.5, 24.0), cq.Vector(0, 1, 0)))
# side walls  (x 0..5 and 115..120)
for y in (18.0, 40.0, 62.0):
    holes.append(cq.Solid.makeCylinder(4.0, 11.0,
                cq.Vector(-2.5, y, 24.0), cq.Vector(1, 0, 0)))
    holes.append(cq.Solid.makeCylinder(4.0, 11.0,
                cq.Vector(112.5, y, 24.0), cq.Vector(1, 0, 0)))

body = body.cut(cq.Workplane("XY").newObject(holes))

# ---- soften the outer top rim ---------------------------------
def _rim(e):
    vs = e.Vertices()
    if len(vs) != 2 or not all(abs(v.Z - H) < 0.1 for v in vs):
        return False
    m = e.Center()
    return m.x < 0.6 or m.x > W - 0.6 or m.y > D - 0.6

body = body.chamfer(body.edges().filter(_rim), 1.2)

result = body