import cadquery as cq

TAB_W, TAB_T = 180.0, 8.0        # tablet width / thickness (10-11" class)

PLATE_T   = 6.0     # wall plate thickness
SHELF_D   = 30.0    # shelf + rail depth out from the wall
SEAT_Z    = 30.0    # seat height (top of shelf)
RAIL_T    = 8.0     # side rail thickness
RAIL_TOP  = 175.0   # top of the side rails
LIP_T     = 8.0     # front lip thickness
LIP_H     = 18.0    # front lip height above the seat
FLANGE_W  = 4.5     # front retaining flange width (overlaps tablet face)
CLR_SIDE  = 1.0     # side clearance per tablet edge
CLR_FACE  = 1.0     # clearance between tablet front face and flange
PLATE_TOP = 112.0   # wall plate height

x_in   = TAB_W/2 + CLR_SIDE      # 91.0 rail inner face
x_out  = x_in + RAIL_T           # 99.0 rail outer face = plate half width
y_face = PLATE_T + TAB_T         # 14.0 tablet front face
y_fl   = y_face + CLR_FACE       # 15.0 flange inner face

def block(x0, x1, y0, y1, z0, z1):
    x0, x1 = min(x0, x1), max(x0, x1)
    return (cq.Workplane("XY")
            .box(x1-x0, y1-y0, z1-z0, centered=(False, False, False))
            .translate((x0, y0, z0)))

# wall plate
holder = block(-x_out, x_out, 0, PLATE_T, 0, PLATE_TOP)
# shelf (tablet seat)
holder = holder.union(block(-x_out, x_out, 0, SHELF_D, 0, SEAT_Z))
# front lip between the rails
holder = holder.union(block(-x_in, x_in, SHELF_D-LIP_T, SHELF_D, SEAT_Z, SEAT_Z+LIP_H))
# side rails with inward front retaining flanges
for s in (1, -1):
    holder = holder.union(block(s*x_in, s*x_out, PLATE_T, SHELF_D, SEAT_Z, RAIL_TOP))
    holder = holder.union(block(s*(x_in-FLANGE_W), s*x_in, y_fl, SHELF_D, SEAT_Z, RAIL_TOP))

# soften the lip's top-front edge
lip_edges = [e for e in holder.edges().vals()
             if abs(e.Center().z - (SEAT_Z+LIP_H)) < 1e-4
             and abs(e.Center().y - SHELF_D) < 1e-4]
if lip_edges:
    holder = holder.fillet(3.0, lip_edges)

# countersunk wall screw holes (flush heads)
for sx in (-1, 1):
    x, z = sx*75.0, 88.0
    shank = cq.Solid.makeCylinder(2.25, PLATE_T+4, cq.Vector(x, -2, z), cq.Vector(0, 1, 0))
    cs    = cq.Solid.makeCone(5.5, 2.25, 3.25, cq.Vector(x, PLATE_T, z), cq.Vector(0, -1, 0))
    holder = holder.cut(cq.Workplane(obj=shank.fuse(cs)))

result = holder