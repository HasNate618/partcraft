import cadquery as cq

# ---------------- parameters (mm) ----------------
H_LEN = 50.0          # horizontal arm length (X)
V_LEN = 60.0          # vertical arm length (Y)
ARM_W = 20.0          # arm width (both arms)
T     = 6.0           # plate thickness
R_OUT = 10.0          # outer corner radius (bull-nose around pivot)
R_IN  = 6.0           # inner (concave) corner fillet
R_END = 3.0           # arm-end corner rounds

PIVOT_D = 6.0
PIVOT_C = (10.0, 10.0)                  # pivot at the corner, 10 mm from each outer edge
HOLE_D  = 4.0
H_HOLE  = (H_LEN - 10.0, ARM_W / 2.0)   # (40, 10) - end hole, horizontal arm
V_HOLE  = (ARM_W / 2.0, V_LEN - 10.0)   # (10, 50) - end hole, vertical arm

BOSS_D = 12.0
BOSS_H = 2.0

# ---------------- L-shaped profile ----------------
pts = [(0, 0), (H_LEN, 0), (H_LEN, ARM_W), (ARM_W, ARM_W), (ARM_W, V_LEN), (0, V_LEN)]

part = cq.Workplane("XY").polyline(pts).close().extrude(T)

# round the vertical edges of the outline (one at a time, different radii)
for r, p in [(R_OUT, (0, 0)),
             (R_IN,  (ARM_W, ARM_W)),
             (R_END, (H_LEN, 0)),
             (R_END, (H_LEN, ARM_W)),
             (R_END, (ARM_W, V_LEN)),
             (R_END, (0, V_LEN))]:
    part = part.edges("|Z").edges(
        cq.selectors.NearestToPointSelector((p[0], p[1], T / 2.0))
    ).fillet(r)

# ---------------- pivot boss (extra bearing length) ----------------
part = part.union(
    cq.Workplane("XY").workplane(offset=T - 1.0)
      .center(*PIVOT_C).circle(BOSS_D / 2.0).extrude(BOSS_H + 1.0)
)

# ---------------- holes ----------------
part = part.cut(
    cq.Workplane("XY").workplane(offset=-1.0)
      .center(*PIVOT_C).circle(PIVOT_D / 2.0).extrude(T + BOSS_H + 2.0)
)
part = part.cut(
    cq.Workplane("XY").workplane(offset=-1.0)
      .center(*H_HOLE).circle(HOLE_D / 2.0).extrude(T + 2.0)
)
part = part.cut(
    cq.Workplane("XY").workplane(offset=-1.0)
      .center(*V_HOLE).circle(HOLE_D / 2.0).extrude(T + 2.0)
)

result = part