import cadquery as cq

# ---- Dimensions (mm) ----
plate = 140.0        # faceplate side length
plate_t = 4.0        # faceplate thickness (4 mm so both 3 mm rim fillets fit)
trans_h = 45.0       # square-to-round transition height
spig_od = 100.0      # spigot outer diameter
wall = 1.2           # spigot wall thickness
spig_id = spig_od - 2 * wall
spig_len = 2.0       # straight spigot length beyond the transition
lip_rad = 2.0        # raised lip radial height (bead for silicone hose grip)
lip_h = 4.0          # lip axial length
hole_d = 4.5         # mounting hole diameter
hole_p = 125.0       # hole square pitch
fil = 3.0            # faceplate edge fillet

z1 = plate_t                 # top of faceplate
z2 = plate_t + trans_h       # end of transition / start of spigot
z3 = z2 + spig_len           # spigot end face

# ---- Outer solid: faceplate + lofted transition + spigot + end lip ----
outer = (
    cq.Workplane("XY")
    .box(plate, plate, plate_t, centered=(True, True, False))
    .union(
        cq.Workplane("XY").workplane(offset=z1)
        .rect(plate, plate).workplane(offset=trans_h)
        .circle(spig_od / 2).loft()
    )
    .union(
        cq.Workplane("XY").workplane(offset=z2)
        .circle(spig_od / 2).extrude(spig_len)
    )
    .union(
        cq.Workplane("XY").workplane(offset=z3 - lip_h)
        .circle(spig_od / 2 + lip_rad).extrude(lip_h)
    )
)

# 3 mm fillets on the faceplate perimeter edges (bottom and top rims)
outer = outer.edges(
    cq.selectors.BoxSelector((-71, -71, -0.5), (71, 71, 0.5))
).fillet(fil)
outer = outer.edges(
    cq.selectors.BoxSelector((-71, -71, z1 - 0.5), (71, 71, z1 + 0.5))
).fillet(fil)

# Chamfer the lip tip so the hose slides over the bead
outer = outer.edges(
    cq.selectors.BoxSelector((-53, -53, z3 - 0.1), (53, 53, z3 + 0.1))
).chamfer(1.5)

# ---- Inner cavity: plate bore + inner transition + spigot bore ----
cavity = (
    cq.Workplane("XY").workplane(offset=-1)
    .circle(spig_id / 2).extrude(plate_t + 1)
    .union(
        cq.Workplane("XY").workplane(offset=z1)
        .rect(plate - 2 * wall, plate - 2 * wall).workplane(offset=trans_h)
        .circle(spig_id / 2).loft()
    )
    .union(
        cq.Workplane("XY").workplane(offset=z2)
        .circle(spig_id / 2).extrude(spig_len + 1)
    )
)
result = outer.cut(cavity)

# ---- Four 4.5 mm mounting holes on 125 mm square pitch ----
holes = (
    cq.Workplane("XY").workplane(offset=-1)
    .pushPoints([(hole_p/2, hole_p/2), (hole_p/2, -hole_p/2),
                 (-hole_p/2, hole_p/2), (-hole_p/2, -hole_p/2)])
    .circle(hole_d / 2).extrude(plate_t + 2)
)
result = result.cut(holes)

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen)