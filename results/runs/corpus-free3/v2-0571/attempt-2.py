import cadquery as cq

# ---- Dimensions (mm) ----
plate_h  = 150.0   # height of each vertical plate
plate_t  = 5.0     # plate thickness
depth    = 100.0   # depth (Y) of plates and base
gap      = 200.0   # clear distance between the two plate inner faces
base_t   = 8.0     # base thickness
base_l   = 220.0   # base length (X)

# base sticks out past each plate outer face
overhang = (base_l - (gap + 2*plate_t)) / 2.0

# ---- Base slab, flat on the build plate ----
result = cq.Workplane("XY").box(base_l, depth, base_t, centered=(True, True, False))

# ---- Two upright plates on top of the base ----
left = (cq.Workplane("XY")
        .box(plate_t, depth, plate_h, centered=(True, True, False))
        .translate((-gap/2 - plate_t/2, 0, base_t)))
right = (cq.Workplane("XY")
         .box(plate_t, depth, plate_h, centered=(True, True, False))
         .translate((gap/2 + plate_t/2, 0, base_t)))

result = result.union(left).union(right)


# ---- Fillet the concave inner corners (plate inner face / base top) ----
class InnerCorner(cq.Selector):
    def filter(self, objectList):
        keep = []
        for e in objectList:
            if e.geomType() != "LINE":
                continue
            c = e.Center()
            if abs(abs(c.x) - gap/2) < 1e-4 and abs(c.z - base_t) < 1e-4:
                keep.append(e)
        return keep


result = result.edges(InnerCorner()).fillet(6.0)
result = result.clean()