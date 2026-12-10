import cadquery as cq

# ---- parameters (mm) ----
L       = 240.0   # length of the main wall (X)
CROSS   = 150.0   # length of the cross arm (+Y)
T       = 5.0     # wall thickness
BASE_W  = 38.0    # width of the foot flange
BASE_H  = 8.0     # height of the foot flange
WALL_H  = 58.0    # wall height above the foot
R_TOP   = 1.5     # top rim rounding
R_VERT  = 2.0     # vertical corner rounding

def bx(xl, yl, zl, xc=0.0, yc=0.0, zc=0.0):
    return (cq.Workplane("XY")
            .box(xl, yl, zl, centered=(True, True, True))
            .translate((xc, yc, zc)))

foot_main  = bx(L,      BASE_W, BASE_H, 0.0, 0.0,     BASE_H / 2)
foot_cross = bx(BASE_W, CROSS,  BASE_H, 0.0, CROSS/2, BASE_H / 2)
wall_main  = bx(L, T, WALL_H, 0.0, 0.0,     BASE_H + WALL_H / 2)
wall_cross = bx(T, CROSS, WALL_H, 0.0, CROSS/2, BASE_H + WALL_H / 2)

part = (foot_main.union(foot_cross)
                 .union(wall_main)
                 .union(wall_cross)
                 .clean())

# soften every vertical corner (outer corners and the concave T junction)
part = part.edges("|Z").fillet(R_VERT)

# round the top rim
part = part.faces(">Z").edges().fillet(R_TOP)

# chamfer the bottom perimeter so it drops into the drawer without snagging
part = part.faces("<Z").edges().chamfer(1.0)

result = part