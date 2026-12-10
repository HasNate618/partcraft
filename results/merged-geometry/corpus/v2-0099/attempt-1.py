import cadquery as cq

# ---------- parameters (mm) ----------
L          = 140.0   # length along the tub rim
D          = 92.0    # overall depth across the rim
T          = 5.0     # dish floor thickness
WALL_H     = 16.0    # retaining wall height above the floor
SIDE_W     = 4.0     # side wall thickness (x direction)
IN_W       = 8.0     # inner wall / inner hook thickness (y)
OUT_W      = 8.0     # outer wall / outer hook thickness (y)
IN_HOOK_D  = 32.0    # how far the inner hook hangs down (tub side)
OUT_HOOK_D = 18.0    # how far the outer hook hangs down
CH_W       = D - IN_W - OUT_W   # 76 mm channel that straddles the rim


def box(x0, y0, z0, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0))


# floor plate (top face at z = 0 -> this is where the rim of the tub touches)
body = box(0, 0, -T, L, D, T)
# inner hook (hangs into the tub)
body = body.union(box(0, 0, -IN_HOOK_D, L, IN_W, IN_HOOK_D))
# outer hook (hangs down the outside of the rim)
body = body.union(box(0, D - OUT_W, -OUT_HOOK_D, L, OUT_W, OUT_HOOK_D))
# side walls (extended 1 mm into the floor so the fuse is volumetric)
body = body.union(box(0, 0, -1, SIDE_W, D, WALL_H + 1))
body = body.union(box(L - SIDE_W, 0, -1, SIDE_W, D, WALL_H + 1))
# inner + outer retaining walls
body = body.union(box(0, 0, -1, L, IN_W, WALL_H + 1))
body = body.union(box(0, D - OUT_W, -1, L, OUT_W, WALL_H + 1))

# soften all vertical corners, then the top rim
body = body.edges("|Z").fillet(3.0)
body = body.faces(">Z").edges().fillet(1.5)

# soap rest rails (soap never sits in the puddle)
for yc in (20.0, 36.0, 52.0, 68.0):
    body = body.union(box(SIDE_W, yc - 1.5, -1.0, L - 2 * SIDE_W, 3.0, 4.0))

# drain slots through the floor, right along the tub side
for xc in (30.0, 70.0, 110.0):
    body = body.cut(box(xc - 12, IN_W, -T - 1, 24.0, 8.0, T + 2))

result = body