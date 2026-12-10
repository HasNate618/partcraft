import cadquery as cq

PLATE_T  = 8.0
PLATE_W  = 46.0
PLATE_H  = 80.0
PROJ     = 60.0
WALL_TOP = 52.0
NOSE_H   = 26.0
NOSE_W   = 34.0

plate = cq.Workplane("XY").box(PLATE_T, PLATE_W, PLATE_H, centered=(False, True, False))

w_back = cq.Wire.makePolygon(
    [
        cq.Vector(PLATE_T, -PLATE_W / 2.0, 0.0),
        cq.Vector(PLATE_T,  PLATE_W / 2.0, 0.0),
        cq.Vector(PLATE_T,  PLATE_W / 2.0, WALL_TOP),
        cq.Vector(PLATE_T, -PLATE_W / 2.0, WALL_TOP),
    ],
    close=True,
)
w_nose = cq.Wire.makePolygon(
    [
        cq.Vector(PROJ, -NOSE_W / 2.0, 0.0),
        cq.Vector(PROJ,  NOSE_W / 2.0, 0.0),
        cq.Vector(PROJ,  NOSE_W / 2.0, NOSE_H),
        cq.Vector(PROJ, -NOSE_W / 2.0, NOSE_H),
    ],
    close=True,
)
wedge = cq.Solid.makeLoft([w_back, w_nose], ruled=True)
result = plate.union(cq.Workplane(obj=wedge))