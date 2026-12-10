import cadquery as cq

# ---- parameters (mm) -------------------------------------------------
L        = 150.0   # rail length, runs along the desk edge (X)
W        = 20.0    # rail width resting on the desktop (Y)
H        = 8.0     # rail height above the desktop (Z)
WALL     = 3.0     # wall thickness
DESK     = 20.0    # desktop thickness
GAP      = 3.0     # clearance gap in the clamp slot
JAW      = 25.0    # jaw depth measured down from the desktop top
SLOT     = DESK + GAP          # 23 mm clear slot
LIP_T    = JAW - SLOT          # 2 mm bottom lip (25 - 23)
LIP_REACH = 12.0   # how far the lip runs under the desktop
RIDGE_H  = 6.0
RIDGE_W  = 4.0
N_RIDGE  = 5

def box(x0, x1, y0, y1, z0, z1):
    """Axis-aligned box with min corner at (x0,y0,z0)."""
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))

# ---- clamp body ------------------------------------------------------
# Desktop edge plane is y = 0, desktop top is z = 0, desktop spans y>0.
rail = box(0, L, -WALL, W, 0, H)                       # 20 x 8 rail on the desk
jaw  = box(0, L, -WALL, 0, -JAW, H)                    # 3 mm outer jaw wall
lip  = box(0, L, -WALL, LIP_REACH, -JAW, -SLOT)        # bottom lip, 3 mm gap
cavity = box(-1, L + 1, 0, W - WALL, -1, H - WALL)     # 3 mm shell, open underside

body = rail.union(jaw).union(lip).cut(cavity)

# ---- pencil-catching ridges -----------------------------------------
pitch = L / N_RIDGE
ridges = None
for i in range(N_RIDGE):
    cx = pitch * (i + 0.5)
    r = box(cx - RIDGE_W / 2, cx + RIDGE_W / 2, -WALL, W, H - 1, H + RIDGE_H)
    ridges = r if ridges is None else ridges.union(r)

result = body.union(ridges).clean()