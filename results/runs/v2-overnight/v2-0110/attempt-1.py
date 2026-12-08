import cadquery as cq

# ---------------------------------------------------------------------------
# DIN-rail clip-on relay enclosure
# Overall 90 (X) x 60 (Y) x 40 (Z) mm. Back face (z=0) mounts on the rail.
# Back wall 9 mm thick carries the 35 mm DIN channel (35.6 wide x 7 deep),
# a fixed retaining lip on +Y and a sprung 8 mm wide latch tongue on -Y.
# Interior: four 7 mm standoffs, 2.5 mm pilot holes, 58 x 44 pattern.
# Right face (+X): 22 x 10 terminal opening. Top: 3 mm ventilation slots.
# ---------------------------------------------------------------------------

L, W, H = 90.0, 60.0, 40.0          # outer envelope
wall = 2.5                           # side / front wall thickness
back_t = 9.0                         # thick back wall for the rail channel

# --- main shell with interior cavity ---------------------------------------
body = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
cavity = (
    cq.Workplane("XY")
    .box(L - 2 * wall, W - 2 * wall, H - wall - back_t, centered=(True, True, False))
    .translate((0, 0, back_t))
)
body = body.cut(cavity)

# --- DIN rail channel: 35.6 mm wide, 7 mm deep groove along the full back --
groove = (
    cq.Workplane("XY")
    .box(L + 2, 35.6, 7.5, centered=(True, True, False))
    .translate((0, 0, -0.5))
)
body = body.cut(groove)

# --- fixed retaining lip on +Y side of channel (captures rail flange) ------
# lip 3 mm wide, 2 mm thick, sits at z = 1.2..3.2 so the 1 mm rail flange
# slides in behind it.
lip = (
    cq.Workplane("XY")
    .box(L, 3.0, 2.0, centered=(True, True, False))
    .translate((0, 16.3, 1.2))
)
body = body.union(lip)

# --- sprung latch tongue on -Y side ----------------------------------------
# 8 mm wide cantilever beam, 2 mm thick, anchored at the +X end, free along
# the rest of its length so it can flex in Z to snap under the rail flange.
tongue = (
    cq.Workplane("XY")
    .box(83.0, 8.0, 2.0, centered=(True, True, False))
    .translate((-3.5, -13.8, 1.2))
)
anchor = (
    cq.Workplane("XY")
    .box(7.0, 8.0, 3.2, centered=(True, True, False))
    .translate((41.5, -13.8, 0.0))
)
# hook tooth at the free end, protruding toward +Y to grab the rail flange
tooth = (
    cq.Workplane("XY")
    .box(6.0, 3.0, 2.0, centered=(True, True, False))
    .translate((-42.0, -16.3, 1.2))
)
body = body.union(tongue).union(anchor).union(tooth)

# --- four PCB standoffs: 7 mm dia, 6 mm tall, 2.5 mm pilot holes, 58 x 44 --
sx, sy = 29.0, 22.0                  # half of 58 and 44 patterns
for px in (-sx, sx):
    for py in (-sy, sy):
        boss = (
            cq.Workplane("XY")
            .circle(3.5)
            .extrude(6.0)
            .translate((px, py, back_t))
        )
        body = body.union(boss)
        pilot = (
            cq.Workplane("XY")
            .circle(1.25)
            .extrude(5.5)
            .translate((px, py, back_t + 0.5))
        )
        body = body.cut(pilot)

# --- terminal access opening on right face: 22 (Y) x 10 (Z) ----------------
opening = (
    cq.Workplane("XY")
    .box(6.0, 22.0, 10.0, centered=(True, True, False))
    .translate((L / 2 - 1.0, 0, 18.0))
)
body = body.cut(opening)

# --- ventilation slots on top: five 3 mm wide slots running along X --------
for vy in (-16.0, -8.0, 0.0, 8.0, 16.0):
    vent = (
        cq.Workplane("XY")
        .box(50.0, 3.0, 4.0, centered=(True, True, False))
        .translate((0, vy, H - wall - 0.5))
    )
    body = body.cut(vent)

result = body