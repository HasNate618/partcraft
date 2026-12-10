import cadquery as cq

# ---------------- backplate: 55 dia x 4 thick, wall face at y=0 ----------------
R_PLATE, T_PLATE = 27.5, 4.0
plate = cq.Workplane("XY").newObject([
    cq.Solid.makeCylinder(R_PLATE, T_PLATE, cq.Vector(0, 0, 0), cq.Vector(0, 1, 0))
]).edges().fillet(1.2)

# ---------------- hook body: 6 mm thick bar, J silhouette in the YZ plane ----
# arm centreline at z = -6, 12 tall (z -12..0), straight out to y = 36,
# then 90 deg bend (centreline R12, inner 6, outer 18) up to z = 16.
ARM_Z = -6.0
s = (
    cq.Workplane("YZ")                     # local (u,v) -> global (0,u,v), extrude +X
    .moveTo(0, -12)
    .lineTo(36, -12)
    .threePointArc((36 + 18 * 0.7071, 6 - 18 * 0.7071), (54, 6))   # outer bend
    .lineTo(54, 16)
    .lineTo(42, 16)
    .lineTo(42, 6)
    .threePointArc((36 + 6 * 0.7071, 6 - 6 * 0.7071), (36, 0))     # inner bend
    .lineTo(0, 0)
    .close()
    .extrude(6)
    .translate((-3, 0, 0))
)

# ---------------- transition: 6 x 12 bar -> 20 x 5 flattened tip ------------
loft = (
    cq.Workplane("XY")
    .workplane(offset=16).rect(6, 12)
    .workplane(offset=6).rect(20, 5)
    .loft()
    .translate((0, 48, 0))
)

# ---------------- flattened, widened tip: 20 wide x 5 thick, rounded -------
pad = (
    cq.Workplane("XY").rect(20, 5.5).extrude(5).edges("|Z").fillet(2.0)
    .rotate((0, 0, 0), (1, 0, 0), -90)
    .translate((0, 45.5, 24.75))
)

hook = plate.union(s).union(loft).union(pad)

# ---------------- two 3.5 mm screw holes -----------------------------------
holes = cq.Workplane("XY").newObject([
    cq.Solid.makeCylinder(1.75, 8, cq.Vector(0, -2, 18), cq.Vector(0, 1, 0)),
    cq.Solid.makeCylinder(1.75, 8, cq.Vector(0, -2, -18), cq.Vector(0, 1, 0)),
])

result = hook.cut(holes).clean()