import cadquery as cq
import math

plate_r, plate_t, pocket_r, pocket_d = 35.0, 6.0, 29.0, 2.0
rod_r, ball_r, R, ANG, L = 4.0, 7.5, 18.0, 110.0, 25.586

a  = math.radians(ANG)
ex = L + R * math.sin(a)
ez = R - R * math.cos(a)
mx = L + R * math.sin(a / 2.0)
mz = R - R * math.cos(a / 2.0)

plate = cq.Workplane("YZ").circle(plate_r).extrude(-plate_t)
plate = plate.edges(">X").fillet(3.0)
pocket = cq.Workplane("YZ").workplane(offset=-plate_t).circle(pocket_r).extrude(-pocket_d)
plate = plate.cut(pocket)

path = (cq.Workplane("XZ")
        .moveTo(-2.0, 0.0).lineTo(L, 0.0)
        .threePointArc((mx, mz), (ex, ez)).wire())
hook = cq.Workplane("YZ").circle(rod_r).sweep(path, transition="round")
ball = cq.Workplane("XY").workplane(offset=ez).center(ex, 0).sphere(ball_r)

solid = plate.union(hook).union(ball)
print("solids:", len(solid.solids().vals()))
print("volume:", solid.val().Volume())
eds = solid.edges().vals()
print("nedges", len(eds))
near = sorted(eds, key=lambda e: e.Center().sub(cq.Vector(0, 0, 4)).Length)
for e in near[:6]:
    c = e.Center()
    print(round(c.x, 2), round(c.y, 2), round(c.z, 2), e.geomType())

# ---- flared root (revolved fillet, f = 5 mm, tangent to face and rod) ----
f = 5.0
flare = (
    cq.Workplane("XZ")
    .moveTo(0.0, rod_r - 1.0)
    .lineTo(0.0, rod_r + f)
    .threePointArc((f - f * math.cos(math.radians(45)), rod_r + f - f * math.sin(math.radians(45))),
                   (f, rod_r))
    .lineTo(f, rod_r - 1.0)
    .close()
    .revolve(360.0, (0.0, 0.0), (1.0, 0.0))
)

solid = solid.union(flare)

# ---- soften the crease where the rod enters the ball ----
jx = ex + 6.34 * math.sin(a)
jz = ez - 6.34 * math.cos(a)
solid = solid.edges(cq.selectors.NearestToPointSelector((jx, 0, jz))).fillet(1.2)

result = solid