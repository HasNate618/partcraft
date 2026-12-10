import cadquery as cq

# ---- parameters (mm) ----
W = 180.0        # width  (x)
H = 200.0        # height on the wall (y)
PLATE_T = 8.0    # back plate thickness (z) = build direction
CR = 15.0        # back plate corner radius

SHELF_BOT = 100.0
SHELF_TOP = 110.0
DEPTH = 95.0     # depth from the wall

WALL_T = 8.0
RIM = 142.0      # tray wall top (y)

LIP_Z0 = 70.0    # ramp start (z)
LIP_SLOPE = 0.6  # rise per unit z
LIP_H = LIP_SLOPE * (DEPTH - LIP_Z0)   # 15 mm

PEG_R = 6.0
PEG_Y = 60.0
PEG_XS = (45.0, 90.0, 135.0)
PEG_Z0, PEG_Z1 = PLATE_T, 45.0

BRK_Y0 = 55.0
BRK_Y1 = 100.0
BRK_Z1 = 60.0

HOLE_D = 5.5
HOLES = ((30.0, 180.0), (150.0, 180.0), (30.0, 25.0), (150.0, 25.0))


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


# 1) back plate with rounded corners
part = (cq.Workplane("XY").rect(W, H).vertices().fillet(CR).extrude(PLATE_T)
        .translate((W / 2.0, H / 2.0, 0)))

# 2) shelf floor
part = part.union(box(0, W, SHELF_BOT, SHELF_TOP, 0, DEPTH))

# 3) tray side walls
part = part.union(box(0, WALL_T, SHELF_TOP, RIM, PLATE_T, DEPTH))
part = part.union(box(W - WALL_T, W, SHELF_TOP, RIM, PLATE_T, DEPTH))

# 4) front lip: triangular prism, underside ramps up toward the front
lip = (cq.Workplane("YZ")
       .polyline([(SHELF_TOP, LIP_Z0),
                  (SHELF_TOP + LIP_H, DEPTH),
                  (SHELF_TOP, DEPTH)])
       .close().extrude(W))
part = part.union(lip)

# 5) triangular side brackets under the shelf
brk = (cq.Workplane("YZ")
       .polyline([(BRK_Y1, BRK_Z1), (BRK_Y0, PLATE_T), (BRK_Y1, PLATE_T)])
       .close().extrude(WALL_T))
part = part.union(brk)
part = part.union(brk.translate((W - WALL_T, 0, 0)))

# 6) key pegs with domed tips
for px in PEG_XS:
    cyl = cq.Solid.makeCylinder(PEG_R, PEG_Z1 - PEG_Z0,
                                cq.Vector(px, PEG_Y, PEG_Z0), cq.Vector(0, 0, 1))
    cap = cq.Solid.makeSphere(PEG_R, cq.Vector(px, PEG_Y, PEG_Z1))
    part = part.union(cq.Workplane("XY").newObject([cyl.fuse(cap)]))

# 7) screw holes through the back plate
for hx, hy in HOLES:
    h = cq.Solid.makeCylinder(HOLE_D / 2.0, 40.0,
                              cq.Vector(hx, hy, -5.0), cq.Vector(0, 0, 1))
    part = part.cut(cq.Workplane("XY").newObject([h]))

result = part