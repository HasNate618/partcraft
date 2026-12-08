import cadquery as cq
import math

# Printer exhaust duct coupler
# - Flange end sits flush against the case panel (4x M4 clearance holes)
# - Barb end accepts 50 mm ID flexible exhaust hose
# Printed flange-down, barb pointing up; all barb ramps are shallow overhangs.

bore_r = 23.0            # 46 mm through-bore
flange_d = 80.0          # flange diameter
flange_t = 5.0           # flange thickness
bolt_circle_r = 34.0     # mounting hole circle
hole_r = 2.25            # 4.5 mm clearance holes for M4 screws
tube_od_r = 25.0         # 50 mm tube outer radius
tube_len = 15.0          # plain tube between flange and barbs
barb_root_r = 24.5       # 49 mm barb root
barb_crest_r = 25.75     # 51.5 mm crest -> grips 50 mm ID hose
n_barbs = 3
barb_period = 10.0       # axial spacing of barbs
barb_ramp = 8.0          # gradual ramp length (insertion side)
tip_len = 3.0            # tapered lead-in tip

z0 = flange_t                     # top of flange
z1 = z0 + tube_len                # start of barb section
total_h = z1 + n_barbs * barb_period + tip_len

# Flange + plain tube
result = cq.Workplane("XY").circle(flange_d / 2).extrude(flange_t)
result = result.union(
    cq.Workplane("XY", origin=(0, 0, z0)).circle(tube_od_r).extrude(tube_len)
)

# Barb section: each barb ramps up root->crest, then drops sharply (shoulder
# faces the flange so the hose cannot pull off toward the panel)
for i in range(n_barbs):
    zb = z1 + i * barb_period
    cone = cq.Solid.makeCone(barb_root_r, barb_crest_r, barb_ramp,
                             cq.Vector(0, 0, zb))
    result = result.union(cq.Workplane(obj=cone))
    cyl = cq.Solid.makeCylinder(barb_root_r, barb_period - barb_ramp,
                                cq.Vector(0, 0, zb + barb_ramp))
    result = result.union(cq.Workplane(obj=cyl))

# Tapered tip so the hose slides on easily
tip = cq.Solid.makeCone(barb_crest_r, barb_root_r - 0.5, tip_len,
                        cq.Vector(0, 0, z1 + n_barbs * barb_period))
result = result.union(cq.Workplane(obj=tip))

# Through-bore
result = result.cut(
    cq.Workplane("XY", origin=(0, 0, -1)).circle(bore_r).extrude(total_h + 2)
)

# 4 mounting holes on the bolt circle, 90 deg apart
for ang in (0, 90, 180, 270):
    x = bolt_circle_r * math.cos(math.radians(ang))
    y = bolt_circle_r * math.sin(math.radians(ang))
    result = result.cut(
        cq.Workplane("XY", origin=(x, y, -1)).circle(hole_r).extrude(flange_t + 2)
    )

# Small chamfer on the flange rim for a clean flush edge
result = result.edges(
    cq.selectors.NearestToPointSelector((flange_d / 2, 0, flange_t))
).chamfer(1.0)

print("height:", total_h)