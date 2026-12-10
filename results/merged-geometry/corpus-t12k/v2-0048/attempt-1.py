import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_W = 80.0      # backplate width  (X)
PLATE_H = 120.0     # backplate height (Z)
PLATE_T = 5.0       # backplate thickness (Y)
ARM_W   = 40.0      # arm / cradle width (X)
ARM_T   = 8.0       # arm thickness (Z)
REACH   = 90.0      # projection of arm from plate front face (Y)
R_IN    = 25.0      # bend inner radius -> 50 mm hose seat
R_OUT   = R_IN + ARM_T
R_MID   = (R_IN + R_OUT) / 2.0
HOLE_D  = 6.0
HOLE_SP = 80.0      # hole spacing (vertical)

# bend centre: outermost point must sit at Y = PLATE_T + REACH
YC = PLATE_T + REACH - R_OUT      # 95 - 33 = 62
ZC = R_IN + ARM_T / 2.0           # 29  (arm centre line at Z = 0)

# ---------------- backplate ----------------
plate = cq.Workplane("XY").box(PLATE_W, PLATE_T, PLATE_H).translate((0, PLATE_T / 2.0, 0))

# ---------------- straight arm (1 mm embedded in plate) ----------------
arm_len = YC - 4.0
arm = (cq.Workplane("XY")
       .box(ARM_W, arm_len, ARM_T)
       .translate((0, 4.0 + arm_len / 2.0, 0)))

# ---------------- curved bend / cradle ----------------
outer = (cq.Workplane("YZ").center(YC, ZC).circle(R_OUT).extrude(ARM_W)
         .translate((-ARM_W / 2.0, 0, 0)))
inner = (cq.Workplane("YZ").center(YC, ZC).circle(R_IN).extrude(ARM_W)
         .translate((-ARM_W / 2.0, 0, 0)))
ring = outer.cut(inner)

# keep only the part of the ring whose tangent-run is on the +Y side of the
# bend centre, up to 150 deg of sweep (open cup, mouth facing up/wall side)
sweep_deg = 150.0
import math
# half-space that removes everything before 270 deg (i.e. keeps y >= YC)
hs = (cq.Workplane("XY").box(ARM_W + 20, 200, 200)
      .translate((0, YC + 100.0, ZC)))
cradle = ring.intersect(hs)

# trim the tip: cut away anything with angle > 60 deg from bend centre
ang = math.radians(sweep_deg - 90.0)   # 60 deg
# cutting plane through centre, normal rotated accordingly
tip_cut = (cq.Workplane("XY").box(400, 400, 200)
           .rotate((0, 0, 0), (1, 0, 0), -sweep_deg)
           .translate((0, YC, ZC)))
cradle = cradle.cut(tip_cut)

# ---------------- assemble ----------------
result = plate.union(arm).union(cradle)

# mounting holes: two dia 6, 80 mm apart, centred vertically on the plate
for z in (-HOLE_SP / 2.0, HOLE_SP / 2.0):
    cutter = cq.Workplane("XZ").center(0, z).circle(HOLE_D / 2.0).extrude(-PLATE_T - 2)
    result = result.cut(cutter)

# tidy: fuse check
result = result.clean()