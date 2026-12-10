import cadquery as cq

# ---------------- parameters (mm) ----------------
plate_w, plate_h, plate_t = 40.0, 52.0, 8.0   # back plate: width, height, thickness
corner_r, front_r = 8.0, 2.0                  # plate corner / front edge rounding

mag_d, mag_depth, mag_z = 12.4, 3.2, 14.0     # pockets for 12 x 3 mm disc magnets

bar_w, bar_t = 14.0, 8.0                      # hook arm width / thickness
bend_y = 18.0                                 # Y of the bend centre
r_in = 4.0                                    # inner bend radius
r_out = r_in + bar_t                          # 12 -> outer bend radius
tip_h = 12.0                                  # straight height of the up-turned tip

y0 = plate_t                                  # front face of the plate

# ---------------- back plate ----------------
plate = (cq.Workplane("XY")
         .box(plate_w, plate_t, plate_h, centered=(True, False, True))
         .edges("|Y").fillet(corner_r)
         .faces(">Y").edges().fillet(front_r))

# ---------------- magnet pockets (opening on the fridge-side face) ----------------
pockets = cq.Compound.makeCompound([
    cq.Solid.makeCylinder(mag_d / 2.0, mag_depth + 0.2,
                          cq.Vector(0, -0.2, zc), cq.Vector(0, 1, 0))
    for zc in (mag_z, -mag_z)])
plate = plate.cut(cq.Workplane(obj=pockets))

# ---------------- hook (J profile extruded across the plate) ----------------
hook_plane = cq.Plane(origin=(0, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0))
hook = (cq.Workplane(hook_plane)
        .moveTo(y0, 0)
        .lineTo(bend_y, 0)
        .threePointArc((bend_y + r_out * 0.70710678, r_out - r_out * 0.70710678),
                       (bend_y + r_out, r_out))
        .lineTo(bend_y + r_out, r_out + tip_h)
        .lineTo(bend_y + r_in, r_out + tip_h)
        .lineTo(bend_y + r_in, r_out)
        .threePointArc((bend_y + r_in * 0.70710678, r_out - r_in * 0.70710678),
                       (bend_y, r_out - r_in))
        .lineTo(y0, bar_t)
        .close()
        .extrude(bar_w / 2.0, both=True))

part = plate.union(hook)

# soften / strengthen the root of the hook where it meets the plate
try:
    part = part.edges(cq.selectors.BoxSelector((-bar_w / 2 - 0.1, plate_t - 0.1, -0.1),
                                               (bar_w / 2 + 0.1, plate_t + 0.1, bar_t + 0.1))
                      ).fillet(2.0)
except Exception:
    pass

# ---------------- orient for printing: back face down on the bed ----------------
result = part.rotate((0, 0, 0), (1, 0, 0), 90)