import cadquery as cq

# --- Latching battery cover for CR2032 holder (all mm) ---
disc_d = 26.0          # disc diameter
disc_h = 4.0           # disc height
recess_d = 22.5        # cell recess diameter (CR2032 is 20 mm, clearance fit)
recess_depth = 2.5     # recess depth measured from underside
tab_w = 6.0            # pry tab width
tab_h = 3.0            # pry tab height (bottom-aligned so a fingernail can pry)
tab_overhang = 2.5     # radial overhang past the rim
nub_d = 1.2            # snap nub diameter (hemispherical, underside)
dimple_d = 1.4         # mating dimple diameter on holder body (not part of cover)
vent_w = 1.0           # vent channel width across recess floor

# Base disc, z = 0 (underside) to z = disc_h (top)
result = cq.Workplane("XY").circle(disc_d / 2).extrude(disc_h)

# Cell recess cut into the underside
recess = cq.Workplane("XY").circle(recess_d / 2).extrude(recess_depth)
result = result.cut(recess)

# Pry tab: 6 x 3 mm block overhanging the rim on +X, embedded 1 mm into the wall
tab = (
    cq.Workplane("XY")
    .box(tab_overhang + 1.0, tab_w, tab_h)
    .translate((disc_d / 2 + (tab_overhang - 1.0) / 2, 0, tab_h / 2))
)
result = result.union(tab)

# Two hemispherical snap nubs on the underside annular face, at +/-Y
# (mid-annulus radius; they snap into the 1.4 mm dimples on the holder)
r_nub = (recess_d / 2 + disc_d / 2) / 2  # 12.125 mm
for sy in (1, -1):
    nub = cq.Workplane("XY").sphere(nub_d / 2).translate((0, sy * r_nub, 0))
    result = result.union(nub)

# Vent channel: 1 mm wide slot cut through the recess floor (z = 2.5 -> top),
# crossing the full recess so the cell can breathe without rattling
vent = (
    cq.Workplane("XY")
    .box(vent_w, recess_d + 1.0, disc_h - recess_depth + 0.5, centered=(True, True, False))
    .translate((0, 0, recess_depth))
)
result = result.cut(vent)

print("Bounding box:", result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)