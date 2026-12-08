import cadquery as cq

# ---- Power brick shell for a 70 x 45 x 32 mm adapter ----
L, W, H = 70.0, 45.0, 32.0          # adapter envelope
t = 2.0                             # wall / floor thickness
outL, outW = L + 2*t, W + 2*t       # 74 x 49 outer footprint
shellH = t + H                      # 34 mm tall bottom shell
lidT = 2.6                          # lid plate thickness (1.6 mm grooves + 1.0 mm roof)
railH = 1.4                         # sliding-rail height
railW = 2.0                         # rail width
clr = 0.2                           # sliding clearance

# ---------- bottom shell ----------
shell = cq.Workplane("XY").box(outL, outW, shellH, centered=(True, True, False))
shell = shell.cut(
    cq.Workplane("XY").box(L, W, H + 2, centered=(True, True, False))
      .translate((0, 0, t))
)

# ---------- sliding rails on top of the side walls (1.4 mm tall) ----------
# rail sits inboard so the lid underside still bears on the wall top
for sy in (1, -1):
    rail = (cq.Workplane("XY").box(outL, railW, railH, centered=(True, True, False))
              .translate((0, sy*(W/2), shellH)))
    shell = shell.union(rail)

# ---------- four 4 mm corner posts with 2 mm pilot holes ----------
postD, postH, pilotD, pilotDepth = 4.0, 6.0, 2.0, 5.0
px, py = L/2 - 1.5, W/2 - 1.5       # posts embed 0.5 mm into the side walls
for sx in (1, -1):
    for sy in (1, -1):
        post = (cq.Workplane("XY").circle(postD/2).extrude(postH)
                  .translate((sx*px, sy*py, t)))
        shell = shell.union(post)
        pilot = (cq.Workplane("XY").circle(pilotD/2).extrude(pilotDepth + 1)
                   .translate((sx*px, sy*py, t + postH - pilotDepth)))
        shell = shell.cut(pilot)

# ---------- strain-relief collar: 10 mm of stacked 1 mm rings ----------
collarY = outW/2                    # front face
ringR = [5.5, 4.5, 5.5, 4.5, 5.5]   # alternating rings, 1 mm each -> 10 mm
for i, r in enumerate(ringR):
    ring = (cq.Workplane("XY").circle(r).extrude(1.0)
              .rotate((0, 0, 0), (1, 0, 0), -90)
              .translate((0, collarY + i, 18)))
    shell = shell.union(ring)

# ---------- 7 mm cable exit hole through collar and wall ----------
hole = (cq.Workplane("XY").circle(3.5).extrude(18)
          .rotate((0, 0, 0), (1, 0, 0), -90)
          .translate((0, collarY - 4, 18)))
shell = shell.cut(hole)

# ---------- two 12 x 4 mm prong slots in the rear face, 12.7 mm apart ----------
for sx in (1, -1):
    slot = (cq.Workplane("XY").box(12, 6, 4, centered=(True, True, True))
              .translate((sx*12.7/2, -outW/2, 20)))
    shell = shell.cut(slot)

# ---------- sliding lid with matching 1.6 mm deep grooves ----------
lid = cq.Workplane("XY").box(outL, outW, lidT, centered=(True, True, False)) \
        .translate((0, 0, shellH))
for sy in (1, -1):
    groove = (cq.Workplane("XY").box(outL + 2, railW + 2*clr, railH + clr,
                                     centered=(True, True, False))
                .translate((0, sy*(W/2), shellH)))
    lid = lid.cut(groove)

result = shell.union(lid)