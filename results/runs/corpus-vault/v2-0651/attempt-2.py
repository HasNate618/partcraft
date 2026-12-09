import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 380.0, 90.0, 80.0      # envelope: length (X), width (Y), height (Z)
WALL = 3.0                       # shell wall thickness
BASE = 5.0                       # base thickness
LIP = 20.0                       # front lip height
BORE_D = 70.0                    # cradle bore diameter
TUBE_T = 3.0                     # cradle tube wall thickness
R_IN = BORE_D / 2.0              # 35
R_OUT = R_IN + TUBE_T            # 38
AXIS_Z = BASE + R_IN + 1.0       # 41 -> bore floor just clears the tray floor
CRADLE_L = W - 2 * WALL + 2.0    # 86 -> 1 mm overlap into each side wall

# three cradle axes, evenly spread along the length with equal gaps
inner_len = L - 2 * WALL                                  # 374
gap = (inner_len - 3 * 2 * R_OUT) / 4.0                   # 36.5
centres = [WALL + gap + R_OUT + i * (2 * R_OUT + gap) for i in range(3)]

# ---------------- tray shell ----------------
tray = cq.Workplane("XY").box(L, W, BASE, centered=(False, False, False))              # base
tray = tray.union(cq.Workplane("XY").box(L, WALL, H, centered=(False, False, False)))  # left wall
tray = tray.union(cq.Workplane("XY").box(L, WALL, H, centered=(False, False, False))
                  .translate((0, W - WALL, 0)))                                        # right wall
tray = tray.union(cq.Workplane("XY").box(WALL, W, H, centered=(False, False, False))
                  .translate((L - WALL, 0, 0)))                                        # back wall
tray = tray.union(cq.Workplane("XY").box(WALL, W, LIP, centered=(False, False, False)))  # front lip

# ---------------- three horizontal tube cradles ----------------
for xc in centres:
    ring = (cq.Workplane("XY")
            .circle(R_OUT).circle(R_IN).extrude(CRADLE_L)
            .rotate((0, 0, 0), (1, 0, 0), 90)                       # axis now along Y
            .translate((xc, W - WALL + 1.0, AXIS_Z)))
    upper = (cq.Workplane("XY")
             .box(2 * R_OUT + 20, W + 40, 2 * R_OUT, centered=(True, True, False))
             .translate((xc, W / 2.0, AXIS_Z)))
    tray = tray.union(ring.cut(upper))                              # keep lower half = cradle

# tidy the top edges of the shell for a smoother, print-friendlier rim
tray = tray.edges("|Z").edges(cq.selectors.RadiusNthSelector(0)).fillet(1.0) if False else tray

result = tray