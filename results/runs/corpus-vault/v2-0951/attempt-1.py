import cadquery as cq
from cadquery import selectors

# ---------------- parameters (mm) ----------------
BAR_D  = 20.0    # crossbar diameter
BAR_L  = 70.0    # crossbar length
STEM_D = 14.0    # stem diameter
STEM_L = 45.0    # stem length below the bar axis
BOSS_D = 11.0    # boss diameter around the pin hole
PIN_D  = 4.2     # pin hole diameter (4 mm pin + clearance)
PIN_Z  = -28.0   # pin hole centre, below the bar axis
BLEND  = 2.5     # blend radius at the bar/stem junction

# crossbar (T top) along X
bar = cq.Workplane("YZ").circle(BAR_D / 2).extrude(BAR_L / 2, both=True)

# stem (T leg) along -Z
stem = cq.Workplane("XY").circle(STEM_D / 2).extrude(-STEM_L)

# local boss where the pin passes through the stem
boss = (
    cq.Workplane("XZ")
    .center(0, PIN_Z)
    .circle(BOSS_D / 2)
    .extrude(STEM_D / 2 + 1.5, both=True)
)

part = bar.union(stem).union(boss)

# blend the bar/stem junction (saddle-shaped seam curves only)
seam = part.edges(selectors.BoxSelector((-9, -9, -19.5), (9, 9, 19.5)))
part = seam.fillet(BLEND)

# pin hole straight through the stem along Y
part = part.cut(
    cq.Workplane("XZ").center(0, PIN_Z).circle(PIN_D / 2).extrude(25, both=True)
)

# soften the ends
part = part.faces(">X").edges().chamfer(1.0)
part = part.faces("<X").edges().chamfer(1.0)
part = part.edges(
    selectors.BoxSelector((-8, -8, -STEM_L - 1), (8, 8, -STEM_L + 1))
).chamfer(1.0)

result = part