import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
DISC_D     = 70.0    # disc diameter
DISC_T     = 6.0     # disc thickness
BOSS_D     = 10.0    # centre boss diameter
BOSS_H     = 4.0     # boss rise above the top face
GROOVE_W   = 3.0     # channel width
GROOVE_D   = 4.0     # channel depth
PITCH      = 5.0     # spiral pitch
R_START    = 7.0     # spiral centre-line start radius
R_END      = 24.5    # spiral centre-line end radius -> 3.5 turns
HOLE_D     = 5.0     # hanging hole diameter
HOLE_POS_R = 30.5    # hanging hole centre radius
N_SEG      = 300

TURNS   = (R_END - R_START) / PITCH
T_MAX   = TURNS * 2.0 * math.pi
Z_FLOOR = DISC_T - GROOVE_D          # groove floor height = 2.0


def spiral_pts(offset):
    """Archimedean spiral centre-line offset radially by `offset`."""
    pts = []
    for i in range(N_SEG + 1):
        t = T_MAX * i / N_SEG
        r = R_START + offset + PITCH * t / (2.0 * math.pi)
        pts.append(cq.Vector(r * math.cos(t), r * math.sin(t), Z_FLOOR))
    return pts


p_out = spiral_pts(+GROOVE_W / 2.0)
p_in  = spiral_pts(-GROOVE_W / 2.0)

e_out     = cq.Edge.makeSpline(p_out)
e_in      = cq.Edge.makeSpline(list(reversed(p_in)))
cap_end   = cq.Edge.makeLine(p_out[-1], p_in[-1])
cap_start = cq.Edge.makeLine(p_in[0], p_out[0])

groove_wire = cq.Wire.assembleEdges([e_out, cap_end, e_in, cap_start])
groove_face = cq.Face.makeFromWires(groove_wire)

# groove cutter: floor of the groove up past the top face
groove_cutter = cq.Workplane("XY").add(groove_face).extrude(GROOVE_D + 1.0)

# disc, with a small chamfer on the bottom edge for printing
disc = cq.Workplane("XY").circle(DISC_D / 2.0).extrude(DISC_T)
disc = disc.edges("<Z").chamfer(0.8)

# raised centre boss
boss = (
    cq.Workplane("XY")
    .workplane(offset=DISC_T)
    .circle(BOSS_D / 2.0)
    .extrude(BOSS_H)
)

body = disc.union(boss).cut(groove_cutter)

# hanging hole near the rim
hole = (
    cq.Workplane("XY")
    .center(HOLE_POS_R, 0)
    .circle(HOLE_D / 2.0)
    .extrude(DISC_T + BOSS_H + 2.0)
    .translate((0, 0, -1.0))
)

result = body.cut(hole)