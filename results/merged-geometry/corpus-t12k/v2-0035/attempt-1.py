import cadquery as cq

# ------------------------------------------------------------------
# Wall hook for an apron
# Mounted orientation:  +X = out of the wall, +Y = width, +Z = up
# ------------------------------------------------------------------
plate_w  = 38.0    # back plate width  (across)
plate_h  = 62.0    # back plate height (up/down on the wall)
plate_t  = 6.0     # back plate thickness
corner_r = 6.0
arm_r    = 6.5     # hook bar radius (13 mm round bar)
screw_z  = 22.0    # screw positions above/below centre
screw_d  = 4.3     # clearance for an M4 screw
csk_d    = 9.2     # countersink head diameter (90 deg)

# ---------------- back plate ----------------
plate = (
    cq.Workplane("YZ")
    .rect(plate_w, plate_h)
    .extrude(-plate_t)          # x = 0 (front) .. -plate_t (wall face)
    .edges("|X")
    .fillet(corner_r)
)

# ---------------- hook arm: 13 mm bar swept along a line + arc ----------------
# start horizontal, then a 65 deg upward bend of R16 -> open hook tip
p0 = cq.Vector(-3.0, 0.0, -6.0)     # buried inside the plate
p1 = cq.Vector(10.0, 0.0, -6.0)
pm = cq.Vector(18.597, 0.0, -3.494) # mid of bend
p2 = cq.Vector(24.501, 0.0, 3.238)  # tip (pointing 65 deg up-forward)

path = cq.Wire.assembleEdges([
    cq.Edge.makeLine(p0, p1),
    cq.Edge.makeThreePointArc(p1, pm, p2),
])

arm = (
    cq.Workplane("YZ", origin=p0.toTuple())
    .circle(arm_r)
    .sweep(path)
)

part = plate.union(arm)

# ---------------- screw holes, countersunk from the front face ----------------
for z in (-screw_z, screw_z):
    part = part.cut(
        cq.Workplane("YZ", origin=(0.0, 0.0, z)).circle(screw_d / 2.0).extrude(-14)
    )
    csk_h = (csk_d - screw_d) / 2.0
    cone = cq.Solid.makeCone(
        screw_d / 2.0, csk_d / 2.0, csk_h,
        cq.Vector(-csk_h, 0.0, z), cq.Vector(1.0, 0.0, 0.0),
    )
    part = part.cut(cq.Workplane(obj=cone))

# ---------------- print orientation: back plate flat on the build plate ----------------
result = (
    part.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), -90)
    .translate(cq.Vector(0, 0, plate_t))
)