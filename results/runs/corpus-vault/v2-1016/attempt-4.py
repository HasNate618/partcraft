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

# probe box around the expected screw axis (x = -9)
probe = cq.Workplane("XY", origin=(-LOBE_X, 0, 8.0)).box(12, 12, 16)
result = thread.intersect(probe)