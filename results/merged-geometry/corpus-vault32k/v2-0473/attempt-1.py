import cadquery as cq
from cadquery.selectors import BoxSelector

# ---------- parameters (mm) ----------
W = 520.0           # overall width  (X)
D = 240.0           # overall depth  (Y)
H = 110.0           # overall height (Z)
T_TOP = 6.0         # top panel thickness
T_WALL = 6.0        # side / divider wall thickness
T_SHELF = 5.0       # shelf thickness
SHELF_Z = 40.0      # shelf underside above desk
R = 4.0             # fillet radius

SUP_H = H - T_TOP                            # 104 : sides + divider reach the top panel
BAY_W = (W - 2.0 * T_WALL - T_WALL) / 2.0    # 251 : clear width of each bay


def slab(w, d, t, cx=0.0, cy=0.0, z0=0.0):
    """Axis aligned slab, w x d x t, centred in X/Y, bottom face at z0."""
    return (cq.Workplane("XY")
            .box(w, d, t, centered=(True, True, False))
            .translate((cx, cy, z0)))


# ---------- top panel : 520 x 240 x 6, rounded corners + rounded top rim ----------
top = slab(W, D, T_TOP, 0.0, 0.0, H - T_TOP)
top = top.edges("|Z").fillet(R)
top = top.faces(">Z").edges().fillet(R)


# ---------- side panels : 6 x 240 x 104, outer vertical corners rounded ----------
def side_panel(cx):
    p = slab(T_WALL, D, SUP_H, cx, 0.0, 0.0)
    x_out = cx + T_WALL / 2.0 if cx > 0 else cx - T_WALL / 2.0
    outer = BoxSelector((x_out - 1.0, -D / 2 - 1.0, 1.0),
                        (x_out + 1.0, D / 2 + 1.0, SUP_H - 1.0))
    return p.edges(outer).fillet(R)


left = side_panel(-(W - T_WALL) / 2.0)
right = side_panel((W - T_WALL) / 2.0)

# ---------- middle divider : 6 x 240 x 104 ----------
divider = slab(T_WALL, D, SUP_H, 0.0, 0.0, 0.0)

# ---------- shelf : 508 x 240 x 5, 40 mm above the desk ----------
shelf = slab(W - 2.0 * T_WALL, D, T_SHELF, 0.0, 0.0, SHELF_Z)

# ---------- one connected frame ----------
result = left.union(right).union(divider).union(shelf).union(top).clean()