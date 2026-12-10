import cadquery as cq

# ------------------------------------------------------------------
# Floor-standing front-wheel dock:  the front wheel rolls into a
# tapered slot (self-locking wedge) and the bike stands upright.
# ------------------------------------------------------------------
BASE_W, BASE_L, BASE_T = 190.0, 200.0, 7.0   # floor plate (wide = anti-tip)
EDGE_CH = 5.0                                # lead-in chamfer (tire rolls up)
WALL_H   = 85.0                              # side wall height
WALL_T   = 11.0                              # side wall thickness
Y_ENTRY, Y_FRONT = 92.0, -68.0               # slot start / end
GAP_E,  GAP_F   = 56.0, 36.0                 # slot width at entry / front
STOP_H, STOP_L  = 50.0, 22.0                 # front stop block
TOP = BASE_T + WALL_H

# ---------------- floor plate ----------------
base = cq.Workplane("XY").box(BASE_W, BASE_L, BASE_T, centered=(True, True, False))
base = base.edges("|Z").fillet(14.0)
base = base.faces(">Z").edges().chamfer(EDGE_CH)

# ---------------- tapered side walls ----------------
def wall(s):
    pts = [(s * GAP_E / 2,               Y_ENTRY),
           (s * GAP_F / 2,               Y_FRONT),
           (s * (GAP_F / 2 + WALL_T),    Y_FRONT),
           (s * (GAP_E / 2 + WALL_T),    Y_ENTRY)]
    return (cq.Workplane("XY").polyline(pts).close()
            .extrude(TOP - 2.0).translate((0, 0, 2.0)))

part = base.union(wall(1)).union(wall(-1))

# ---------------- front stop ----------------
stop_w = GAP_F + 2 * WALL_T
stop = (cq.Workplane("XY")
        .box(stop_w, STOP_L, STOP_H + BASE_T - 2.0, centered=(True, True, False))
        .translate((0, Y_FRONT - STOP_L / 2, 2.0)))
part = part.union(stop)

# ---------------- floor fixing holes (M6, counterbored) ----------------
holes = None
for x in (-62.0, 62.0):
    for y in (-50.0, 50.0):
        thru = cq.Workplane("XY").moveTo(x, y).circle(3.3).extrude(BASE_T + 2)
        cb   = (cq.Workplane("XY").workplane(offset=BASE_T - 3.5)
                .moveTo(x, y).circle(6.0).extrude(5.0))
        h = thru.union(cb)
        holes = h if holes is None else holes.union(h)

part = part.cut(holes)

result = part.clean()
print("solids:", result.solids().size())