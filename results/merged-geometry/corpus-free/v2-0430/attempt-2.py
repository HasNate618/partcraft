import cadquery as cq

# ---------------- dimensions (mm) ----------------
BAR_D      = 25.0                  # handlebar tube diameter
BORE_R     = (BAR_D + 0.6) / 2.0   # bore with clearance
COLLAR_R   = 22.0
COLLAR_L   = 34.0

# ---------------- collar on the handlebar ----------------
body = cq.Workplane("YZ").circle(COLLAR_R).extrude(COLLAR_L / 2, both=True)

# clamp ears (bolt squeezes the slit shut)
body = body.union(cq.Workplane("XY").box(COLLAR_L, 7.0, 22.0).translate((0,  5.5, -27.0)))
body = body.union(cq.Workplane("XY").box(COLLAR_L, 7.0, 22.0).translate((0, -5.5, -27.0)))

# ---------------- arm from collar up to tray ----------------
arm = (cq.Workplane("YZ")
       .polyline([(8.54, 6.94), (-43.46, 70.94), (-60.54, 57.06), (-8.54, -6.94)])
       .close().extrude(COLLAR_L / 2, both=True))
body = body.union(arm)

# ---------------- rear gusset web ----------------
gus = (cq.Workplane("YZ")
       .polyline([(16.0, 14.0), (-24.8, 120.7), (-26.0, 32.0)])
       .close().extrude(COLLAR_L / 2, both=True))
body = body.union(gus)

# ---------------- tablet tray (built flat, then tilted) ----------------
bp    = cq.Workplane("XY").box(210, 12, 120).translate((0, 6, 0))     # back plate
ledge = cq.Workplane("XY").box(210, 24, 22).translate((0, 0, -49))    # bottom shelf
wallL = cq.Workplane("XY").box(12, 24, 120).translate((-99, 0, 0))    # side wall
wallR = cq.Workplane("XY").box(12, 24, 120).translate(( 99, 0, 0))
tray = (bp.union(ledge).union(wallL).union(wallR)
          .rotate((0, 0, 0), (1, 0, 0), -30)
          .translate((0, -35, 115)))
body = body.union(tray)

# ---------------- handlebar bore ----------------
body = body.cut(cq.Workplane("YZ").circle(BORE_R).extrude(30, both=True))

# ---------------- clamping slit ----------------
body = body.cut(cq.Workplane("XY").box(40, 4.0, 22).translate((0, 0, -19)))

# ---------------- M5 bolt hole ----------------
bolt = (cq.Workplane("XY").circle(2.75).extrude(24, both=True)
        .rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 0, -31)))
body = body.cut(bolt)

# ---------------- M5 hex nut pocket ----------------
nut = (cq.Workplane("XY").polygon(6, 9.6).extrude(4.5)
       .rotate((0, 0, 0), (1, 0, 0), 90).translate((0, -5.5, -31)))
body = body.cut(nut)

# lay the tray back face flat on the print bed
body = body.rotate((0, 0, 0), (1, 0, 0), -60)
bb = body.val().BoundingBox()
body = body.translate((0, 0, -bb.zmin))
result = body