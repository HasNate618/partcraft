import cadquery as cq

# ------------------------------------------------------------------ envelope
# design coords: X = width, Y = depth (back face at Y=0), Z = height
W, D, H = 300.0, 100.0, 120.0

BACK_T   = 6.0      # back panel thickness
WALL     = 5.0      # side wall thickness
SHELF_D  = 40.0     # bottom shelf depth (from inner face of back panel)
SHELF_T  = 5.0      # shelf / floor thickness
LIP_H    = 25.0     # front lip height above the shelf
LIP_T    = 5.0      # front lip thickness
RIB_H    = 15.0     # divider rib height above the shelf
RIB_T    = 5.0      # divider rib thickness
RIB_PITCH = 100.0   # divider rib spacing
CORNER_R = 12.0     # rounded corner radius


def blk(x0, y0, z0, dx, dy, dz):
    """axis aligned block, lower corner at (x0,y0,z0)"""
    return (cq.Workplane("XY")
            .box(dx, dy, dz, centered=False)
            .translate((x0, y0, z0)))


parts = []
# back panel
parts.append(blk(0, 0, 0, W, BACK_T, H))
# side walls (full depth, full height)
parts.append(blk(0, BACK_T, 0, WALL, D - BACK_T, H))
parts.append(blk(W - WALL, BACK_T, 0, WALL, D - BACK_T, H))
# bottom shelf
parts.append(blk(WALL, 0, 0, W - 2 * WALL, BACK_T + SHELF_D, SHELF_T))
# front lip at the front edge of the shelf
parts.append(blk(WALL, BACK_T + SHELF_D - LIP_T, SHELF_T,
                 W - 2 * WALL, LIP_T, LIP_H))
# divider ribs at 100 mm pitch (ties back panel to front lip)
for cx in (RIB_PITCH, 2 * RIB_PITCH):
    parts.append(blk(cx - RIB_T / 2, BACK_T, SHELF_T,
                     RIB_T, SHELF_D - LIP_T, RIB_H))

part = parts[0]
for p in parts[1:]:
    part = part.union(p)
part = part.clean()

# ------------------------------------------------------- rounded corners
# the four outer vertical corners (edges running along the depth axis)
corner_edges = []
for e in part.edges().vals():
    bb = e.BoundingBox()
    if bb.xlen < 1e-6 and bb.zlen < 1e-6 and bb.ylen > 1.0:
        at_x = min(abs(bb.xmin), abs(bb.xmin - W))
        at_z = min(abs(bb.zmin), abs(bb.zmin - H))
        if at_x < 1e-6 and at_z < 1e-6:
            corner_edges.append(e)

part = cq.Workplane(obj=part.val().fillet(CORNER_R, corner_edges))

# ------------------------------------------- print orientation: back down
# back face (Y=0) lands on the bed -> 300 x 120 footprint, 100 mm tall print
result = part.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, H, 0))