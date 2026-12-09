import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_W, PLATE_H = 48.0, 48.0      # wall plate
PLATE_T = 8.0
CORNER_R = 8.0                     # corner rounds, concentric with the screws

ROD_D = 25.0                       # rod it carries
SEAT_R = ROD_D / 2 + 0.9           # 13.4  seat radius (fits 25 - 26.8 mm rods)
WALL_T = 5.0
OUTER_R = SEAT_R + WALL_T          # 18.0
LIP_H = 6.0                        # retaining lip height above the rod axis
TROUGH_L = 38.0                    # how far the cradle projects from the plate

HOLE_D, CSK_D = 4.3, 8.0           # M4 clearance + 90 deg countersink
PITCH = 32.0                       # screw spacing (holes on the corner-round centres)

# Built already in printing orientation:
#   +X = along the wall,  +Y = "up" when mounted,  +Z = away from the wall.
plate = (
    cq.Workplane("XY")
    .box(PLATE_W, PLATE_H, PLATE_T)
    .edges("|Z")
    .fillet(CORNER_R)
    .translate((0, 0, PLATE_T / 2))
)

# cradle: vertical extrusion of a U section (round seat + two retaining lips)
cradle = (
    cq.Workplane("XY")
    .moveTo(-OUTER_R, 0)
    .threePointArc((0, -OUTER_R), (OUTER_R, 0))
    .lineTo(OUTER_R, LIP_H)
    .lineTo(SEAT_R, LIP_H)
    .lineTo(SEAT_R, 0)
    .threePointArc((0, -SEAT_R), (-SEAT_R, 0))
    .lineTo(-SEAT_R, LIP_H)
    .lineTo(-OUTER_R, LIP_H)
    .close()
    .extrude(TROUGH_L)
    .translate((0, 0, PLATE_T))
)

body = plate.union(cradle)

# ---------------- 4 countersunk screw holes ----------------
pts = [(-PITCH/2, -PITCH/2), (PITCH/2, -PITCH/2),
       (-PITCH/2, PITCH/2), (PITCH/2, PITCH/2)]
csk_h = (CSK_D - HOLE_D) / 2.0     # 1.85 deep for a 90 deg countersink

cutters = []
for hx, hy in pts:
    cutters.append(cq.Solid.makeCylinder(
        HOLE_D/2, PLATE_T + 2.0, cq.Vector(hx, hy, -1.0), cq.Vector(0, 0, 1)))
    cutters.append(cq.Solid.makeCone(
        HOLE_D/2, CSK_D/2, csk_h,
        cq.Vector(hx, hy, PLATE_T - csk_h), cq.Vector(0, 0, 1)))

cutter = cutters[0]
for c in cutters[1:]:
    cutter = cutter.fuse(c)

result = body.cut(cq.Workplane("XY").newObject([cutter]))