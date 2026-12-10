import cadquery as cq

R_BASE = 34.0
R_RIM = 96.0
H = 66.0
FLOOR_Z = 8.0
OFF = 7.0

outer = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_BASE, 0)
    .lineTo(R_RIM, H)
    .lineTo(0, H)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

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

# probe: only the interior floor fillet, generous radius, to confirm it applies
floor_sel = cq.selectors.BoxSelector((-40, -40, FLOOR_Z - 1.0), (40, 40, FLOOR_Z + 1.0))
res = res.edges(floor_sel).fillet(10.0)

result = res