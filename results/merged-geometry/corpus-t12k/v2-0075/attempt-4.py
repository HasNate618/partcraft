import cadquery as cq

# ---------------- wall-mounted phone dock (charges in place) ----------------
PLATE_W, PLATE_H, PLATE_T = 100.0, 200.0, 6.0   # back plate on the wall
CUP_W    = 96.0                                  # pocket width
GAP      = 22.0                                  # pocket depth (plate face -> front wall)
FRONT_T  = 6.0
FLOOR_Z  = 34.0                                  # top face of the cup floor
FRONT_H  = 50.0                                  # front wall height above the floor
SIDE_H   = 25.0
SIDE_T   = 6.0
SLOT_W   = 16.0                                  # charging cable slot
FRONT_Y  = PLATE_T + GAP                         # 28  inner face of front wall
BACK_Y   = PLATE_T + GAP + FRONT_T               # 34  outer face

# back plate  (x -50..50, y 0..6, z 0..200) with rounded top corners
class _ShortEdges(cq.selectors.Selector):
    def filter(self, objectList):
        return [e for e in objectList if e.Length() < 10.0]

part = cq.Workplane("XY").box(PLATE_W, PLATE_T, PLATE_H, centered=(True, False, False))
part = (part.edges(cq.selectors.BoxSelector((-PLATE_W / 2 - 1, -1, PLATE_H - 1),
                                            (PLATE_W / 2 + 1, PLATE_T + 1, PLATE_H + 1)))
            .edges(_ShortEdges())
            .fillet(10.0))

# front retaining wall  (y 28..34, z 34..84)
part = part.union(
    cq.Workplane("XY").box(CUP_W, FRONT_T, FRONT_H, centered=(True, False, False))
      .translate((0, FRONT_Y, FLOOR_Z)))

# side walls  (x +/-42..48, y 6..28, z 34..59)
for sx in (-1, 1):
    part = part.union(
        cq.Workplane("XY").box(SIDE_T, GAP, SIDE_H, centered=(True, False, False))
          .translate((sx * (CUP_W / 2 - SIDE_T / 2), PLATE_T, FLOOR_Z)))

# cup floor: flat top at FLOOR_Z, 45 deg self-supporting ramp underneath
floor = (cq.Workplane("YZ")
         .moveTo(PLATE_T, 0)
         .lineTo(BACK_Y, FLOOR_Z - FRONT_T)
         .lineTo(BACK_Y, FLOOR_Z)
         .lineTo(PLATE_T, FLOOR_Z)
         .close()
         .extrude(CUP_W)
         .translate((-CUP_W / 2, 0, 0)))
part = part.union(floor)

# charging cable slot through the floor (splits it into two support ledges)
slot = (cq.Workplane("XY").box(SLOT_W, GAP, FLOOR_Z + 2, centered=(True, False, False))
        .translate((0, PLATE_T, -1)))
part = part.cut(slot)

# countersunk wall-mounting screw holes (front face)
for (hx, hz) in [(-36, 186), (36, 186), (0, 150)]:
    thru = cq.Solid.makeCylinder(2.25, 10, cq.Vector(hx, -1, hz), cq.Vector(0, 1, 0))
    csk  = cq.Solid.makeCone(4.5, 2.25, 2.25, cq.Vector(hx, PLATE_T, hz), cq.Vector(0, -1, 0))
    part = part.cut(thru).cut(csk)

# soften the two top corners of the back plate
corner_edges = [e for e in part.edges(cq.selectors.BoxSelector((-51, -1, 199), (51, 7, 201))).vals()
                if e.Length() < 10]
part = part.fillet(10.0, corner_edges)

result = part.val()