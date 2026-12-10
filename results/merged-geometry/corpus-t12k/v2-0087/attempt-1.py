import cadquery as cq

# Coordinate system:  X = width,  Y = depth out of the wall,  Z = height
# The plate back face sits on Y = 0 (wall / print bed).

# ---------------- wall plate ----------------
plate = cq.Workplane("XY").box(70, 7, 95).translate((0, 3.5, 47.5))
plate = plate.edges("|Y").fillet(8)          # rounded silhouette corners
plate = plate.faces(">Y").edges().fillet(2)  # soft roundover on the front face

# ---------------- countersunk screw holes ----------------
holes = cq.Workplane("XY")
for zc in (16, 80):
    thru = cq.Solid.makeCylinder(2.5, 12.0, cq.Vector(0, -1, zc), cq.Vector(0, 1, 0))
    csk = cq.Solid.makeCone(2.5, 4.75, 2.25, cq.Vector(0, 4.75, zc), cq.Vector(0, 1, 0))
    holes = holes.add(thru.fuse(csk))
plate = plate.cut(holes)

# ---------------- horizontal arm of the hook ----------------
arm = cq.Workplane("XY").box(26, 52, 11).translate((0, 26, 60))

# ---------------- 90 deg bend (annulus sector) ----------------
axis_pt = cq.Vector(-13, 52, 80)
outer = cq.Solid.makeCylinder(25.5, 26, axis_pt, cq.Vector(1, 0, 0))
inner = cq.Solid.makeCylinder(14.5, 26, axis_pt, cq.Vector(1, 0, 0))
quad = cq.Solid.makeBox(26, 44, 80.5, cq.Vector(-13, 52, -0.5))
bend = cq.Workplane("XY").add(outer.cut(inner).intersect(quad))

# ---------------- vertical riser + rounded tip ----------------
riser = cq.Workplane("XY").box(26, 11, 20).translate((0, 72, 90))
tip = cq.Workplane("XY").add(
    cq.Solid.makeCylinder(5.5, 26, cq.Vector(-13, 72, 100), cq.Vector(1, 0, 0))
)

# ---------------- 45 deg self-supporting gusset ----------------
gusset = (
    cq.Workplane("YZ")
    .polyline([(6, 24), (45, 63), (6, 63)])
    .close()
    .extrude(26)
    .translate((-13, 0, 0))
)

# ---------------- assemble ----------------
part = plate
for s in (arm, bend, riser, tip, gusset):
    part = part.union(s)

result = part.clean()