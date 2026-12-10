import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
PLATE_R = 27.5    # 55 mm backplate
PLATE_T = 4.0
ROD_R   = 3.0     # 6 mm hook body
BEND_R  = 10.0
OUT_Y   = 41.0    # end of straight run / bend tangent point
DROP    = 3.0     # short vertical between the two bends
TIP_W   = 20.0    # 20 mm wide flattened tip
TIP_T   = 4.0     # tip thickness
SCREW_D = 3.5
SCREW_Z = 17.0

# ---------------- backplate ----------------
wall_pl = cq.Plane(origin=(0, 0, 0), xDir=(1, 0, 0), normal=(0, 1, 0))
plate = cq.Workplane(wall_pl).circle(PLATE_R).extrude(PLATE_T)

# ---------------- hook path (in the YZ plane) ----------------
# bend 1 centre = (OUT_Y, -BEND_R); bend 2 centre = (OUT_Y, -BEND_R-DROP)
c1 = (OUT_Y, -BEND_R)
c2 = (OUT_Y, -BEND_R - DROP)
m1 = (c1[0] + BEND_R * math.cos(math.radians(45)),
      c1[1] + BEND_R * math.sin(math.radians(45)))
m2 = (c2[0] + BEND_R * math.cos(math.radians(-45)),
      c2[1] + BEND_R * math.sin(math.radians(-45)))

path = (cq.Workplane("YZ")
        .moveTo(0, 0)
        .lineTo(OUT_Y, 0)
        .threePointArc(m1, (OUT_Y + BEND_R, -BEND_R))
        .lineTo(OUT_Y + BEND_R, -BEND_R - DROP)
        .threePointArc(m2, (OUT_Y, -BEND_R - DROP - BEND_R))
        .lineTo(38.0, -BEND_R - DROP - BEND_R))

prof = cq.Workplane(cq.Plane(origin=(0, 0, 0), xDir=(1, 0, 0), normal=(0, 1, 0))).circle(ROD_R)
rod = prof.sweep(path)

# ---------------- flattened tip (loft circle -> 20 x 4 slot) ----------------
z_tip = -BEND_R - DROP - BEND_R          # -23
tip_pl = cq.Plane(origin=(0, 40.0, z_tip), xDir=(1, 0, 0), normal=(0, -1, 0))
tip = (cq.Workplane(tip_pl)
       .circle(ROD_R)
       .workplane(offset=13.0)
       .slot2D(TIP_W, TIP_T)
       .loft(ruled=True))

# ---------------- assemble ----------------
body = plate.union(rod).union(tip)

# ---------------- screw holes ----------------
for zz in (SCREW_Z, -SCREW_Z):
    hole = (cq.Workplane(cq.Plane(origin=(0, -1.0, zz), xDir=(1, 0, 0), normal=(0, 1, 0)))
            .circle(SCREW_D / 2.0).extrude(7.0))
    body = body.cut(hole)

# ---------------- blend the rod into the plate face ----------------
body = body.edges(cq.selectors.BoxSelector((-4, 3.5, -4), (4, 4.5, 4))).fillet(2.0)

result = body