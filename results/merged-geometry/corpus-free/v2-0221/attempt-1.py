import cadquery as cq

L, W, H = 210.0, 110.0, 20.0
WALL = 4.5
FLOOR_Z = 7.0

# ---------------- outer body ----------------
tray = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z").fillet(18.0)
    .faces("<Z").edges().fillet(3.0)
)

# ---------------- main pocket ----------------
pocket = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR_Z)
    .rect(L - 2 * WALL, W - 2 * WALL)
    .extrude(H - FLOOR_Z + 1.0)
    .edges("|Z").fillet(13.5)
    .faces("<Z").edges().fillet(4.0)
)
tray = tray.cut(pocket)

# ---------------- round the top rim ----------------
rim_sel = cq.selectors.BoxSelector((-500, -500, H - 0.5), (500, 500, H + 0.5))
tray = tray.edges(rim_sel).fillet(2.0)

# ---------------- divider rib (wallet | watch) ----------------
rib = (
    cq.Workplane("XZ")
    .rect(6.0, 10.0)
    .extrude(106.0, both=True)
    .edges(">Z").fillet(2.5)
    .translate((28.0, 0.0, 12.0))
)
tray = tray.union(rib)

# ---------------- wallet seat recess ----------------
wallet = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR_Z - 2.0)
    .center(-37.75, 0.0)
    .rect(104.0, 82.0)
    .extrude(3.0)
    .edges("|Z").fillet(10.0)
    .faces("<Z").edges().fillet(1.5)
)
tray = tray.cut(wallet)

# ---------------- watch well ----------------
well = (
    cq.Workplane("XY")
    .workplane(offset=3.0)
    .center(66.0, 0.0)
    .circle(29.0)
    .extrude(8.0)
    .faces("<Z").edges().fillet(3.0)
)
tray = tray.cut(well)

# ---------------- watch cushion ----------------
cushion = (
    cq.Workplane("XY")
    .workplane(offset=3.0)
    .center(66.0, 0.0)
    .circle(21.0)
    .extrude(11.0)
    .faces(">Z").edges().fillet(8.0)
    .faces("<Z").edges().fillet(2.0)
)
tray = tray.union(cushion)

result = tray