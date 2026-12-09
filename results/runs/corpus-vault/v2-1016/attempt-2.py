import cadquery as cq
from math import tan, radians

PITCH    = 1.27
MAJOR_R  = 3.125
DEPTH    = 0.60
MINOR_R  = MAJOR_R - DEPTH
CREST_W  = 0.16
ROOT_W   = CREST_W + 2.0 * DEPTH * tan(radians(40))
STUD_LEN = 8.0
PLATE_T  = 5.0
LOBE_X   = 9.0

z0 = PLATE_T - PITCH
helix = cq.Wire.makeHelix(PITCH, STUD_LEN + PITCH, MINOR_R,
                          center=(-LOBE_X, 0, z0))
pts = [(-0.25, -ROOT_W / 2.0), (DEPTH, -CREST_W / 2.0),
       (DEPTH, CREST_W / 2.0), (-0.25, ROOT_W / 2.0)]
thread = (cq.Workplane("XZ", origin=(-LOBE_X + MINOR_R, 0, z0))
          .polyline(pts).close()
          .sweep(helix, isFrenet=True))
s = thread.val()
print("solid?", s.ShapeType())
print("bbox", s.BoundingBox().xmin, s.BoundingBox().xmax,
      s.BoundingBox().ymin, s.BoundingBox().ymax,
      s.BoundingBox().zmin, s.BoundingBox().zmax)
print("volume", s.Volume())
result = thread