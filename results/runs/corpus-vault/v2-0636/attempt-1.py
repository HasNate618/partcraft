import cadquery as cq

# --- parameters (mm) ---
L, W, H = 400.0, 60.0, 40.0    # trough envelope: length, width, depth
T = 3.0                         # wall / base / flange thickness
SLOT = 12.0                     # cable slot width in the top
TAB_L, TAB_W, TAB_Y = 20.0, 14.0, 18.0   # screw tab extension, width, Y offset
SCREW_D = 4.0

# --- outer shell ---
trough = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))

# --- hollow it: open top and open ends => one continuous channel ---
cav = (cq.Workplane("XY")
       .box(L + 2.0, W - 2.0 * T, H - T, centered=(True, True, False))
       .translate((0, 0, T)))
trough = trough.cut(cav)

# --- top flanges leaving the 12 mm central slot ---
fw = (W - SLOT) / 2.0            # 24 mm flange width each side (overlaps wall top)
fy = SLOT / 2.0 + fw / 2.0       # 18 mm from centreline
for s in (1, -1):
    trough = trough.union(
        cq.Workplane("XY")
        .box(L, fw, T, centered=(True, True, False))
        .translate((0, s * fy, H - T)))

# --- screw tabs, flush with the base, two per end ---
for sx in (1, -1):
    for sy in (1, -1):
        trough = trough.union(
            cq.Workplane("XY")
            .box(TAB_L, TAB_W, T, centered=(True, True, False))
            .translate((sx * (L / 2.0 + TAB_L / 2.0), sy * TAB_Y, 0)))

# --- 4 mm screw holes through the tabs ---
pts = [(sx * (L / 2.0 + TAB_L / 2.0), sy * TAB_Y) for sx in (1, -1) for sy in (1, -1)]
holes = (cq.Workplane("XY").pushPoints(pts)
         .circle(SCREW_D / 2.0).extrude(T + 2.0).translate((0, 0, -1.0)))
trough = trough.cut(holes)

result = trough