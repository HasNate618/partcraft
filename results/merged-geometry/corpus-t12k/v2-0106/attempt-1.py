import cadquery as cq

# ---------- backplate: 50 wide (X) x 80 tall (Z) x 3 thick (Y) ----------
back = cq.Workplane("XY").box(50, 3, 80).translate((0, 1.5, 40))
back = back.edges("|Y").fillet(2.0)

# ---------- forward J-hook, 60 mm forward, extruded 12 mm thick in X ----------
hook_plane = cq.Plane(origin=(-6, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0))
hook = (
    cq.Workplane(hook_plane)
    .moveTo(1, 45)
    .lineTo(42.5, 45)
    .threePointArc((60, 62.5), (42.5, 80))
    .lineTo(42.5, 70)
    .threePointArc((50, 62.5), (42.5, 55))
    .lineTo(1, 55)
    .close()
    .extrude(12)
)

# ---------- drying bar: 40 wide x 32 deep x 3 thick, three 8 mm slots ----------
bar = cq.Workplane("XY").box(40, 32, 3).translate((0, 16, 23.5))
for xc in (-12, 0, 12):
    bar = bar.cut(cq.Workplane("XY").box(8, 23, 12).translate((xc, 17.5, 23.5)))

# ---------- two triangular stiffening gussets under the bar ----------
gussets = None
for x0 in (-20, 16):
    g = (
        cq.Workplane(cq.Plane(origin=(x0, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0)))
        .moveTo(1, 23)
        .lineTo(20, 23)
        .lineTo(1, 37)
        .close()
        .extrude(4)
    )
    gussets = g if gussets is None else gussets.union(g)

part = back.union(hook).union(bar).union(gussets)

# ---------- two 4 mm mounting holes through the backplate ----------
for z in (14, 66):
    part = part.cut(
        cq.Workplane("XY")
        .circle(2.0)
        .extrude(14)
        .rotate((0, 0, 0), (1, 0, 0), -90)
        .translate((0, -3, z))
    )

result = part