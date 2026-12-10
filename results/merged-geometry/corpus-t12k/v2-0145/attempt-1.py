import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, T = 245.0, 205.0, 6.0        # tray width, depth, plate thickness
R = 25.0                            # plan corner radius
LIP_H, LIP_T = 10.0, 7.0            # front lip (catches the laptop)
RAIL_H, RAIL_T, RAIL_LEN = 5.0, 6.0, 150.0   # side rails
GW, GD, PITCH = 4.0, 3.0, 24.0      # underside grip grooves
HOLE_D = 7.0                        # vent holes

# ---- helpers -------------------------------------------------------------
def prism(h):
    """Rounded-rectangle prism of height h sitting on z=0."""
    return (cq.Workplane("XY")
            .rect(L, W)
            .extrude(h)
            .edges("|Z").fillet(R))

def slab(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0)
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))

# ---- base plate ----------------------------------------------------------
body = prism(T)

# ---- front lip (full width, follows the rounded plan) --------------------
lip = prism(T + LIP_H).intersect(
    slab(-L/2 - 1, L/2 + 1, -W/2 - 1, -W/2 + LIP_T, -1, T + LIP_H + 1))
body = body.union(lip)

# ---- two short side rails at the front ----------------------------------
for sx in (-1, 1):
    if sx < 0:
        x0, x1 = -L/2 - 1, -L/2 + RAIL_T
    else:
        x0, x1 = L/2 - RAIL_T, L/2 + 1
    rail = prism(T + RAIL_H).intersect(
        slab(x0, x1, -W/2 - 1, -W/2 + RAIL_LEN, -1, T + RAIL_H + 1))
    body = body.union(rail)

# ---- finger notches in the front lip (lift the laptop out) --------------
for nx in (-85.0, 85.0):
    body = body.cut(slab(nx - 14, nx + 14,
                         -W/2 - 1, -W/2 + LIP_T + 1,
                         T + LIP_H - 4.0, T + LIP_H + 2))

# ---- underside cross-hatch grip grooves ----------------------------------
groove_ys = [-96.0 + PITCH * i for i in range(9)]   # ridges running along X
for y in groove_ys:
    body = body.cut(slab(-L/2 - 1, L/2 + 1, y - GW/2, y + GW/2, -1, GD))

groove_xs = [-108.0 + PITCH * i for i in range(10)]  # ridges running along Y
for x in groove_xs:
    body = body.cut(slab(x - GW/2, x + GW/2, -W/2 - 1, W/2 + 1, -1, GD))

# ---- ventilation holes in the pad centres -------------------------------
hole_xs = [x + PITCH/2 for x in groove_xs[:-1]]
hole_ys = [y + PITCH/2 for y in groove_ys[:-1]]
pts = [(x, y) for x in hole_xs for y in hole_ys]
vent = (cq.Workplane("XY")
        .pushPoints(pts)
        .circle(HOLE_D / 2.0)
        .extrude(T + 2)
        .translate((0, 0, -1)))
body = body.cut(vent)

# ---- soften the top edges of the front lip ------------------------------
body = body.faces(">Z").edges().fillet(1.2)

result = body