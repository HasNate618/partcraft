import cadquery as cq

# quick diagnostic: the same divider slab, isolated, to confirm its size
R_RIM, R_RIM_IN, R_FLOOR, H, FLOOR, LAP = 55.0, 52.0, 45.0, 22.0, 4.0, 0.4
DIV_Y0, DIV_Y1, DIV_TOP = 19.0, 22.0, 20.5

def revolve_profile(pts):
    return (cq.Workplane("XZ").polyline(pts).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)))

z_low = FLOOR - 2.0
slope = (R_RIM_IN - R_FLOOR) / (H - FLOOR)
r_low = R_FLOOR - (FLOOR - z_low) * slope + LAP
cavity = revolve_profile([(0.0, z_low), (r_low, z_low),
                          (R_RIM_IN + LAP, H), (R_RIM_IN + LAP, H + 4.0),
                          (0.0, H + 4.0)])

result = (cq.Workplane("XY")
          .box(2 * (R_RIM + 2), DIV_Y1 - DIV_Y0, DIV_TOP, centered=(True, True, False))
          .translate((0.0, 0.5 * (DIV_Y0 + DIV_Y1), 0.0))
          .intersect(cavity))