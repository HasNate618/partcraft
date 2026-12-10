import cadquery as cq

# ---------- dimensions (mm) ----------
plate_w, plate_h, plate_t = 42.0, 60.0, 6.0   # wall / cabinet mounting plate
plate_r = 8.0                                  # corner radius
screw_d, cs_d = 4.4, 9.0                       # screw clearance + countersink dia
screw_off = 20.0                               # screw offset from centre (Y)
peg_r = 4.5                                    # peg radius (9 mm peg)
peg_top = 48.0                                 # peg length above plate bottom
collar_r = 8.0                                 # retaining collar radius
lean = 12.0                                    # peg tilt-up, degrees

# ---------- mounting plate (flat on the bed when printed) ----------
plate = (
    cq.Workplane("XY")
    .rect(plate_w, plate_h)
    .extrude(plate_t)
    .edges("|Z")
    .fillet(plate_r)
)

# ---------- screw holes with countersink in the top (front) face ----------
cs_depth = (cs_d - screw_d) / 2.0              # 90 deg included countersink
holes = (
    cq.Workplane("XY")
    .pushPoints([(0, screw_off), (0, -screw_off)])
    .circle(screw_d / 2.0)
    .extrude(plate_t + 4.0)
    .translate((0, 0, -2.0))
)
csk = cq.Workplane("XY")
for y in (screw_off, -screw_off):
    csk = csk.add(
        cq.Solid.makeCone(
            screw_d / 2.0,
            cs_d / 2.0 + 1.0,
            cs_depth + 1.0,
            cq.Vector(0, y, plate_t - cs_depth),
            cq.Vector(0, 0, 1),
        )
    )
plate = plate.cut(holes).cut(csk)

# ---------- hook peg: revolved profile, flared root, retaining collar ----------
profile = [
    (0.0, plate_t - 1.0),          # on axis, buried in the plate
    (9.5, plate_t - 1.0),          # root flare base
    (peg_r, plate_t + 8.0),        # flare blends into the peg
    (peg_r, peg_top),              # peg end
    (collar_r, peg_top + 4.5),     # collar underside (self-supporting cone)
    (collar_r, peg_top + 6.5),     # collar band
    (5.0, peg_top + 8.0),          # rounded collar tip
    (0.0, peg_top + 8.0),          # back to the axis
]
peg = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
    .rotate((0, 0, plate_t), (1, 0, plate_t), -lean)
)

result = plate.union(peg).clean()