import cadquery as cq
import math

H = 100.0            # overall height
R_OUT = 33.0         # cup outer radius
WALL = 3.5
R_IN = R_OUT - WALL
R_BASE = 37.0        # base flange radius
FLANGE_H = 6.0
TAPER_TOP = 14.0
FLOOR_EDGE = 7.5     # interior floor height at the wall
FLOOR_C = 9.5        # interior floor height at the centre (domed)
DROP = 20.0          # how much lower the front rim is than the back
NOTCH_W = 14.0
NOTCH_BOT = 74.0
DR = 3.0             # drain hole radius
DR_R = 25.0          # drain hole pitch radius


def cyl(r, h, z):
    return cq.Solid.makeCylinder(r, h, cq.Vector(0, 0, z), cq.Vector(0, 0, 1))


def cone(r1, r2, h, z):
    return cq.Solid.makeCone(r1, r2, h, cq.Vector(0, 0, z), cq.Vector(0, 0, 1))


# ---- outer shell: flat flange, tapered transition, straight cup wall ----
outer = (cyl(R_BASE, FLANGE_H, 0)
         .fuse(cone(R_BASE, R_OUT, TAPER_TOP - FLANGE_H, FLANGE_H))
         .fuse(cyl(R_OUT, H - TAPER_TOP, TAPER_TOP)))

# ---- interior cavity: domed floor draining out to the walls ----
cavity = (cyl(R_IN, H - FLOOR_C + 3.0, FLOOR_C)
          .fuse(cone(R_IN, 0.0, FLOOR_C - FLOOR_EDGE, FLOOR_EDGE)))

w = cq.Workplane("XY").add(outer.cut(cavity))

# ---- slanted rim: low at the front (+Y) so the brush leans out ----
a = math.atan2(DROP, 2 * R_OUT)
rimcut = (cq.Workplane("XY").box(160, 160, 60, centered=(True, True, False))
          .rotate((0, 0, 0), (1, 0, 0), -math.degrees(a))
          .translate((0, 0, H - DROP / 2.0)))
w = w.cut(rimcut)

# ---- handle saddle notch in the low front rim ----
nb = (cq.Workplane("XY").box(NOTCH_W, 26, 60, centered=(True, True, False))
      .translate((0, 32.0, NOTCH_BOT + 6.0)))
nc = cq.Workplane("XY").add(
    cq.Solid.makeCylinder(6.0, 30.0,
                          cq.Vector(0, 17.0, NOTCH_BOT + 6.0),
                          cq.Vector(0, 1, 0)))
w = w.cut(nb).cut(nc)

# ---- four drain holes through the thick base ----
pts = [(DR_R * math.cos(math.radians(45 + 90 * i)),
        DR_R * math.sin(math.radians(45 + 90 * i))) for i in range(4)]
w = w.cut(cq.Workplane("XY").pushPoints(pts).circle(DR).extrude(20, both=True))

# ---- drainage channels in the underside ----
g1 = cq.Workplane("XY").box(2 * R_BASE + 8, 3.0, 3.5).translate((0, 0, -0.25))
g2 = cq.Workplane("XY").box(3.0, 2 * R_BASE + 8, 3.5).translate((0, 0, -0.25))
cross = (g1.union(g2)
         .union(g1.rotate((0, 0, 0), (0, 0, 1), 45))
         .union(g2.rotate((0, 0, 0), (0, 0, 1), 45)))
w = w.cut(cross)

result = w