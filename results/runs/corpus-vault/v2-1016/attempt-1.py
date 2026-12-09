import cadquery as cq
from math import tan, radians

# ---------------- 1/4"-20 UNC thread (adapted for FDM printing) ----------------
PITCH    = 1.27                     # 20 TPI
MAJOR_R  = 3.125                    # nominal 3.175, undersized for print fit
DEPTH    = 0.60                     # radial thread depth (shallower prints better)
MINOR_R  = MAJOR_R - DEPTH          # 2.525
CREST_W  = 0.16                     # flat crest width
ROOT_W   = CREST_W + 2.0 * DEPTH * tan(radians(40))
STUD_LEN = 8.0                      # thread length above the plate face

# ---------------- body ----------------
PLATE_T, PLATE_L, PLATE_W = 5.0, 40.0, 22.0
END_R  = PLATE_W / 2.0              # 11
LOBE_X = PLATE_L / 2.0 - END_R      # 9
COLLAR_R, COLLAR_H = 8.5, 3.0
SLOT_L, SLOT_W = 16.0, 4.6

# ---- base plate (stadium 40 x 22 x 5, rounded ends r11) ----
plate = (cq.Workplane("XY")
         .moveTo(-LOBE_X, -END_R).lineTo(LOBE_X, -END_R)
         .threePointArc((LOBE_X + END_R, 0), (LOBE_X, END_R))
         .lineTo(-LOBE_X, END_R)
         .threePointArc((-LOBE_X - END_R, 0), (-LOBE_X, -END_R))
         .close().extrude(PLATE_T))
plate = plate.faces(">Z").edges().fillet(0.8).faces("<Z").edges().fillet(0.8)

# ---- finger-grip collar around the screw ----
collar = (cq.Workplane("XY", origin=(-LOBE_X, 0, 0))
          .circle(COLLAR_R).extrude(PLATE_T + COLLAR_H))

# ---- screw core ----
core = (cq.Workplane("XY", origin=(-LOBE_X, 0, 0))
        .circle(MINOR_R).extrude(PLATE_T + STUD_LEN))

# ---- helical thread ----
z0 = PLATE_T - PITCH
helix = cq.Wire.makeHelix(PITCH, STUD_LEN + PITCH, MINOR_R,
                          center=(-LOBE_X, 0, z0))
pts = [(-0.25, -ROOT_W / 2.0), (DEPTH, -CREST_W / 2.0),
       (DEPTH, CREST_W / 2.0), (-0.25, ROOT_W / 2.0)]
thread = (cq.Workplane("XZ", origin=(-LOBE_X + MINOR_R, 0, z0))
          .polyline(pts).close()
          .sweep(helix, isFrenet=True))

body = plate.union(collar).union(core).union(thread)

# ---- screw tip chamfer (45 deg, 0.9 deep, leaves ~D4.4 nose) ----
zc   = PLATE_T + STUD_LEN - 0.9
cone = cq.Solid.makeCone(MAJOR_R, 0.01, MAJOR_R,
                         pnt=cq.Vector(-LOBE_X, 0, zc), dir=cq.Vector(0, 0, 1))
cyl  = cq.Solid.makeCylinder(MAJOR_R + 0.5, 2.5,
                             pnt=cq.Vector(-LOBE_X, 0, zc), dir=cq.Vector(0, 0, 1))
tip_cutter = cyl.cut(cone)
body = body.cut(cq.Workplane("XY").newObject([tip_cutter]))

# ---- knurl flutes on the collar ----
flutes = (cq.Workplane("XY", origin=(-LOBE_X, 0, PLATE_T))
          .moveTo(COLLAR_R, 0).circle(0.85)
          .polarArray(COLLAR_R, 0, 360, 24)
          .extrude(COLLAR_H + 0.5))
body = body.cut(flutes)

# ---- strap slot, rounded rims ----
hw, hc = SLOT_W / 2.0, (SLOT_L - SLOT_W) / 2.0
slot_tool = (cq.Workplane("XY", origin=(LOBE_X, 0, -1.0))
             .moveTo(-hc, -hw).lineTo(hc, -hw)
             .threePointArc((hc + hw, 0), (hc, hw))
             .lineTo(-hc, hw)
             .threePointArc((-hc - hw, 0), (-hc, -hw))
             .close()
             .extrude(PLATE_T + 2.0))
slot_tool = (slot_tool.faces(">Z").edges().fillet(0.9)
             .faces("<Z").edges().fillet(0.9))
body = body.cut(slot_tool)

result = body