import cadquery as cq

# ---------------- dimensions (mm) ----------------
base_dia     = 200.0   # base disc diameter
base_thk     = 8.0     # base disc thickness
post_dia     = 18.0    # central post diameter
post_hgt     = 90.0    # post height above the base top
plate_dia    = 120.0   # top plate diameter
plate_thk    = 6.0     # top plate thickness
bolt_circle  = 80.0    # mounting hole bolt circle dia
hole_dia     = 4.0     # mounting hole dia
gusset_thk   = 5.0     # gusset rib thickness
gusset_reach = 50.0    # outer radius reached by the ribs

post_top  = base_thk + post_hgt          # 98  (top of post / top of plate)
plate_bot = post_top - plate_thk         # 92  (underside of top plate)

# ---------------- base disc ----------------
result = cq.Workplane("XY").circle(base_dia / 2).extrude(base_thk)

# ---------------- central post ----------------
result = result.union(
    cq.Workplane("XY").workplane(offset=base_thk).circle(post_dia / 2).extrude(post_hgt)
)

# ---------------- top plate, flush with post top ----------------
result = result.union(
    cq.Workplane("XY").workplane(offset=plate_bot).circle(plate_dia / 2).extrude(plate_thk)
)

# ---------------- 4 gusset ribs (post -> plate underside) ----------------
# profile drawn in the XZ plane: (x, y) local -> (X, Z) global
profile = [
    (post_dia / 2 - 3.0, base_thk - 2.0),      # root buried in the base
    (post_dia / 2 - 3.0, plate_bot + 2.0),     # top buried in the plate
    (gusset_reach,       plate_bot + 2.0),
]
rib = cq.Workplane("XZ").polyline(profile).close().extrude(gusset_thk / 2)
rib = rib.union(rib.mirror("XZ"))              # symmetric 5 mm thick rib
for i in range(4):
    result = result.union(rib.rotate((0, 0, 0), (0, 0, 1), 45.0 + 90.0 * i))

# ---------------- 4 x 4 mm mounting holes through the plate ----------------
r = bolt_circle / 2
hole_pts = [(r, 0), (0, r), (-r, 0), (0, -r)]
result = result.cut(
    cq.Workplane("XY")
    .workplane(offset=plate_bot - 1.0)
    .pushPoints(hole_pts)
    .circle(hole_dia / 2)
    .extrude(plate_thk + 2.0)
)

result = result.clean()