import cadquery as cq
import math

W = 70.0          # overall width
T = 6.0           # body thickness (base + backrest)
LIP_T = 6.0       # front lip thickness
LIP_H = 8.0       # front lip height above tray floor
D_BASE = 46.0     # base depth
TRAY_D = 16.0     # tray floor depth
RAKE = 20.0       # backrest rake from vertical
BACK_H = 65.0     # backrest height above tray floor

tr = math.tan(math.radians(RAKE))
cosr = math.cos(math.radians(RAKE))

y_ff = LIP_T                    # tray floor front
y_bf = LIP_T + TRAY_D           # tray floor back (backrest face at floor)
z_f = T                         # tray floor height
z_top = z_f + BACK_H            # top of backrest
y_top_f = y_bf + BACK_H * tr
y_top_b = y_top_f + T / cosr
y_rear_floor = y_bf + T / cosr
z_C = z_f + (D_BASE - y_rear_floor) / tr

pts = [
    (0.0, 0.0),
    (D_BASE, 0.0),
    (D_BASE, z_C),
    (y_top_b, z_top),
    (y_top_f, z_top),
    (y_bf, z_f),
    (y_ff, z_f),
    (y_ff, z_f + LIP_H),
    (0.0, z_f + LIP_H),
]

part = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0.0, 0.0))
)

# --- fillets -------------------------------------------------------------
def close(a, b, tol=1e-4):
    return abs(a - b) < tol

def pick_x_edges(wp, y, z, tol=1e-3):
    return wp.edges(
        cq.selectors.BoxSelector(
            cq.Vector(-W, y - tol, z - tol), cq.Vector(W, y + tol, z + tol)
        )
    )

# 1. profile (cross-width) fillets, one call per radius
part = pick_x_edges(part, y_bf, z_f).fillet(3.0)          # floor -> backrest (concave)
part = pick_x_edges(part, y_ff, z_f).fillet(2.0)          # floor -> lip (concave)
part = pick_x_edges(part, y_top_f, z_top).fillet(2.0)     # backrest top front
part = pick_x_edges(part, y_top_b, z_top).fillet(2.0)     # backrest top rear
part = pick_x_edges(part, y_ff, z_f + LIP_H).fillet(1.5)  # lip top inner
part = pick_x_edges(part, 0.0, z_f + LIP_H).fillet(1.5)   # lip top outer
part = pick_x_edges(part, D_BASE, z_C).fillet(3.0)        # rear wall -> raked back

# 2. side silhouette rounds on both ends (leave bottom edges sharp)
end_edges = part.faces(">X").edges().not(cq.selectors.BoxSelector(
    cq.Vector(W, -1, -1), cq.Vector(W, D_BASE + 30, 0.6)))
part = end_edges.fillet(1.5)
end_edges = part.faces("<X").edges().not(cq.selectors.BoxSelector(
    cq.Vector(-W, -1, -1), cq.Vector(-W, D_BASE + 30, 0.6)))
part = end_edges.fillet(1.5)

# 3. drain holes in the tray floor, through the base
holes = (
    cq.Workplane("XY")
    .pushPoints([(-22.0, 14.0), (0.0, 14.0), (22.0, 14.0)])
    .circle(2.0)
    .extrude(T)
)
part = part.cut(holes)

result = part