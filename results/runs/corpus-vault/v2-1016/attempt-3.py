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
INNER    = -0.8            # buried tab depth into the core

z0 = PLATE_T - PITCH
helix = cq.Wire.makeHelix(PITCH, STUD_LEN + PITCH, MINOR_R,
                          center=(-LOBE_X, 0, z0))
pts = [(INNER, -ROOT_W / 2.0), (DEPTH, -CREST_W / 2.0),
       (DEPTH, CREST_W / 2.0), (INNER, ROOT_W / 2.0)]
thread = (cq.Workplane("XZ", origin=(-LOBE_X + MINOR_R, 0, z0))
          .polyline(pts).close()
          .sweep(helix, isFrenet=True))

core = (cq.Workplane("XY", origin=(-LOBE_X, 0, 0))
        .circle(MINOR_R).extrude(PLATE_T + STUD_LEN))

result = core.union(thread)