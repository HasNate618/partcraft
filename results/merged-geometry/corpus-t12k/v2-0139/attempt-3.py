import cadquery as cq

# ---------------- parameters (mm) ----------------
jar_d      = 46.0      # nominal spice jar body diameter
fit        = 2.0       # radial clearance per side (sloppy printed fit)
hole_d     = jar_d + 2*fit
wall       = 2.6       # tube wall thickness
cham       = 1.2       # lead-in chamfer at the top of each cup
pitch_x    = 56.0
pitch_y    = 56.0
cols, rows = 3, 2
tube_h     = 30.0      # cup height -> keeps tall jars from tipping
base_t     = 3.0
rim        = 5.0       # flat margin on the base plate beyond the cups
corner_r   = 8.0

half_w = (cols-1)*pitch_x/2 + hole_d/2 + wall + rim
half_d = (rows-1)*pitch_y/2 + hole_d/2 + wall + rim
W, D   = 2*half_w, 2*half_d

pts = [((c-(cols-1)/2.0)*pitch_x, (r-(rows-1)/2.0)*pitch_y)
       for c in range(cols) for r in range(rows)]

# rounded base plate
base = cq.Workplane("XY").rect(W, D).extrude(base_t).edges("|Z").fillet(corner_r)

# six vertical cups: annular tubes, joined by the base plate (no bridging, prints flat)
outer = cq.Workplane("XY").pushPoints(pts).circle(hole_d/2 + wall).extrude(tube_h)
inner = cq.Workplane("XY").pushPoints(pts).circle(hole_d/2).extrude(tube_h + 1)

# conical lead-in at the top of each cup (wider opening for easy jar insertion)
cones = [cq.Solid.makeCone(hole_d/2, hole_d/2 + cham, cham,
                           cq.Vector(x, y, tube_h - cham)) for (x, y) in pts]
inner = inner.union(cq.Workplane(obj=cq.Compound.makeCompound(cones)))

tubes = outer.cut(inner)

result = base.union(tubes)