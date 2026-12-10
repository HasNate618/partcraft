import cadquery as cq

# ---- main dimensions (mm) ----
H = 220.0          # overall height
WB, DB, RB = 200.0, 140.0, 20.0   # outer bottom width / depth / corner radius
WT, DT, RT = 240.0, 170.0, 26.0   # outer top width / depth / corner radius
WALL = 4.0
BASE = 6.0
LIP = 12.0         # total extra width of the flared rim
LIP_H = 14.0       # height of the flare
K = 0.7071067811865476

def lerp(a, b, t):
    return a + (b - a) * t

def outer_at(z):
    t = z / H
    return lerp(WB, WT, t), lerp(DB, DT, t), lerp(RB, RT, t)

def prof(w, d, r, z):
    """Rounded-rectangle wire of overall size w x d, corner radius r, at height z."""
    A, B = w / 2.0, d / 2.0
    ax, by = A - r, B - r
    wp = (cq.Workplane("XY")
          .moveTo(-ax, -B)
          .lineTo(ax, -B)
          .threePointArc(cq.Vector(ax + r * K, -by - r + r * K), cq.Vector(A, -by))
          .lineTo(A, by)
          .threePointArc(cq.Vector(ax + r * K, by + r * K), cq.Vector(ax, B))
          .lineTo(-ax, B)
          .threePointArc(cq.Vector(-ax - r * K, by + r * K), cq.Vector(-A, by))
          .lineTo(-A, -by)
          .threePointArc(cq.Vector(-ax - r * K, -by - r * K), cq.Vector(-ax, -B))
          .close())
    return wp.wire().val().translate(cq.Vector(0, 0, z))

# ---- outer body (ruled loft, flared at the top) ----
w2, d2, r2 = outer_at(H - LIP_H)
outer = cq.Solid.makeLoft(
    [prof(WB, DB, RB, 0.0),
     prof(w2, d2, r2, H - LIP_H),
     prof(WT + LIP, DT + LIP, RT + LIP / 2.0, H)],
    ruled=True)

# ---- inner cavity (constant wall follows the taper) ----
def inner_at(z):
    w, d, r = outer_at(z)
    return w - 2 * WALL, d - 2 * WALL, max(r - WALL, 1.0)

c1 = inner_at(BASE)
c2 = inner_at(H + 8.0)
cavity = cq.Solid.makeLoft(
    [prof(c1[0], c1[1], c1[2], BASE),
     prof(c2[0], c2[1], c2[2], H + 8.0)],
    ruled=True)

body = cq.Workplane(obj=outer.cut(cavity))

# ---- soften the bottom edge and the rim edges ----
body = body.faces("<Z").edges().fillet(3.0)
body = body.faces(">Z").edges().fillet(3.0)

# ---- paw print vent through the front wall ----
slugs = []
pad = (0.0, 105.0, 17.0)
toes = [(-29.0, 131.0, 9.0), (-10.0, 150.0, 9.0), (10.0, 150.0, 9.0), (29.0, 131.0, 9.0)]
for (x, z, r) in [pad] + toes:
    slugs.append(cq.Solid.makeCylinder(r, 140.0,
                                       cq.Vector(x, 10.0, z),
                                       cq.Vector(0, 1, 0)))
vent = slugs[0]
for s in slugs[1:]:
    vent = vent.fuse(s)
body = body.cut(vent)

result = body.val()