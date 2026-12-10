import cadquery as cq

R_BASE = 34.0
R_RIM = 96.0
H = 66.0
FLOOR_Z = 8.0
OFF = 7.0

# Outer body: flat bottom on the build plate, straight conical flare upward
outer = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_BASE, 0)
    .lineTo(R_RIM, H)
    .lineTo(0, H)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# Inner cavity: floor at FLOOR_Z, wall parallel to the outside (7 mm radial offset)
slope = (R_RIM - R_BASE) / H
r_floor = R_BASE + slope * FLOOR_Z - OFF
r_top = R_BASE + slope * (H + 4.0) - OFF

cavity = (
    cq.Workplane("XZ")
    .moveTo(0, FLOOR_Z)
    .lineTo(r_floor, FLOOR_Z)
    .lineTo(r_top, H + 4.0)
    .lineTo(0, H + 4.0)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

res = outer.cut(cavity)

# round the rim lip
res = res.edges(">Z").fillet(2.0)

# soften the interior floor-to-wall junction (easy to wipe clean)
floor_sel = cq.selectors.BoxSelector((-40, -40, FLOOR_Z - 1.0), (40, 40, FLOOR_Z + 1.0))
res = res.edges(floor_sel).fillet(5.0)

# soften the bottom contact edge
base_sel = cq.selectors.BoxSelector((-40, -40, -0.5), (40, 40, 0.5))
res = res.edges(base_sel).fillet(3.0)

result = res