import cadquery as cq

# Router wall bracket: vertical backplate screws to wall, horizontal shelf
# carries the router, front lip stops it sliding off, gussets take the load.
# All dimensions in mm, modelled in "as-hung" orientation.

W      = 140.0   # overall width
BP_T   = 8.0     # backplate thickness
BP_H   = 160.0   # backplate height
SHELF_D = 100.0  # shelf depth (front-to-back)
SHELF_T = 12.0   # shelf thickness
SHELF_Z = 48.0   # height of shelf underside above backplate bottom
LIP_H  = 18.0    # front retaining lip height above shelf
LIP_T  = 8.0     # lip thickness
GUS_T  = 8.0     # gusset thickness

# --- backplate (wall face at Y=0, front face at Y=8) ---
back = (cq.Workplane("XY")
        .box(W, BP_T, BP_H, centered=(True, True, False))
        .translate((0, BP_T / 2, 0)))
back = back.edges("|Y").fillet(8.0)  # round the four corners

# --- shelf and front lip ---
shelf = (cq.Workplane("XY")
         .box(W, SHELF_D, SHELF_T, centered=(True, False, False))
         .translate((0, BP_T, SHELF_Z)))
lip = (cq.Workplane("XY")
       .box(W, LIP_T, LIP_H, centered=(True, False, False))
       .translate((0, BP_T + SHELF_D - LIP_T, SHELF_Z + SHELF_T)))

# --- triangular gussets under the shelf, at both sides ---
gus1 = (cq.Workplane("YZ")
        .polyline([(BP_T, SHELF_Z), (BP_T, 8.0), (BP_T + SHELF_D - 10.0, SHELF_Z)])
        .close().extrude(GUS_T).translate((-W / 2, 0, 0)))
gus2 = gus1.translate((W - GUS_T, 0, 0))

result = back.union(shelf).union(lip).union(gus1).union(gus2)

# --- vent slots in the shelf (3 long rounded slots) ---
shelf_slots = (cq.Workplane("XY").workplane(offset=SHELF_Z - 8)
               .pushPoints([(-40, 55), (0, 55), (40, 55)])
               .slot2D(70, 8, 90).extrude(SHELF_T + 16))
result = result.cut(shelf_slots)

# --- vent slots in the backplate (4 vertical rounded slots) ---
bp_slots = (cq.Workplane("XZ").workplane(offset=-20)
            .pushPoints([(-45, 110), (-15, 110), (15, 110), (45, 110)])
            .slot2D(60, 8, 90).extrude(40))
result = result.cut(bp_slots)

# --- 4 countersunk mounting holes (M5 clearance, 90-deg csk) ---
hole_pts = [(-55, 25), (55, 25), (-55, 145), (55, 145)]
holes = (cq.Workplane("XZ").workplane(offset=-10)
         .pushPoints(hole_pts).circle(2.75).extrude(30))
result = result.cut(holes)

import math
csk_tan = math.tan(math.radians(45.0))  # 90 deg included angle
for (x, z) in hole_pts:
    cone = cq.Solid.makeCone(6.35, 2.75, 4.22,
                             cq.Vector(x, 9.0, z), cq.Vector(0, -1, 0))
    result = result.cut(cq.Workplane(obj=cone))

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen)