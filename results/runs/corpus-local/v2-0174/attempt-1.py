import cadquery as cq
import math

# ---- parameters -------------------------------------------------------------
R          = 35.0   # disc radius (70 mm dia)
T          = 6.0    # disc thickness
G_DEPTH    = 4.0    # groove depth into top face
G_WIDTH    = 3.0    # groove channel width
PITCH      = 5.0    # radial pitch per turn
TURNS      = 3.25   # number of spiral turns
R_START    = 8.0    # spiral centreline start radius (clears the boss)
BOSS_R     = 5.0    # centre boss radius (10 mm dia)
BOSS_H     = 4.0    # boss height above top face
HOLE_D     = 5.0    # hanging hole diameter
HOLE_R     = 30.5   # hanging hole radial position (solid outer rim)
CHAM       = 0.8    # cosmetic/print chamfers

# ---- spiral groove profile (Archimedean, constant radial width) -------------
b      = PITCH / (2.0 * math.pi)
th_max = TURNS * 2.0 * math.pi
n      = int(round(160 * TURNS))

def spiral(offset):
    pts = []
    for i in range(n + 1):
        th = th_max * i / n
        r  = R_START + b * th + offset
        pts.append((r * math.cos(th), r * math.sin(th)))
    return pts

outline = spiral(-G_WIDTH / 2.0) + spiral(G_WIDTH / 2.0)[::-1]

groove = (
    cq.Workplane("XY")
    .polyline(outline).close()
    .extrude(G_DEPTH)
    .translate((0, 0, T - G_DEPTH))
)

# ---- disc with chamfered top rim -------------------------------------------
disc = cq.Workplane("XY").circle(R).extrude(T)
disc = disc.faces(">Z").edges().chamfer(CHAM)

# ---- centre boss ------------------------------------------------------------
boss = cq.Workplane("XY").workplane(offset=T).circle(BOSS_R).extrude(BOSS_H)
boss = boss.faces(">Z").edges().chamfer(CHAM)

# ---- assemble ---------------------------------------------------------------
part = disc.union(boss)
part = part.cut(groove)
part = part.cut(
    cq.Workplane("XY").center(HOLE_R, 0).circle(HOLE_D / 2.0).extrude(T + BOSS_H)
)
part = part.faces("<Z").edges().chamfer(0.5)

result = part