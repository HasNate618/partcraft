import cadquery as cq

# ---------- dimensions (mm) ----------
R_BASE   = 46.0    # outer radius at the bottom
R_RIM    = 55.0    # outer radius at the rim
H        = 22.0    # overall height
R_RIM_IN = 52.0    # inner radius at the rim (3 mm wide rim)
R_FLOOR  = 45.0    # inner radius where the sloped wall meets the floor
FLOOR    = 4.0     # floor thickness
DIV_Y0   = 19.0    # divider band start (y)
DIV_Y1   = 22.0    # divider band end -> 3 mm thick wall
DIV_TOP  = 20.5    # divider top (1.5 mm below the rim)
LAP      = 0.4     # union overlap into the outer wall


def revolve_profile(pts):
    return (cq.Workplane("XZ")
            .polyline(pts).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)))


# ---- outer bowl shell: sloped wall + flat floor, closed profile about Z ----
shell = revolve_profile([
    (0.0, 0.0),
    (R_BASE, 0.0),
    (R_RIM, H),
    (R_RIM_IN, H),
    (R_FLOOR, FLOOR),
    (0.0, FLOOR),
])

# soften the outside edges (still just the simple revolved shell here)
shell = shell.faces("<Z").edges().chamfer(2.0)      # 45 deg print-friendly base chamfer
rim_edge = [e for e in shell.faces(">Z").edges().vals()
            if e.BoundingBox().xmax > R_RIM - 0.1]
shell = shell.newObject(rim_edge).fillet(1.5)       # rounded outer rim

# ---- cavity volume, extended 2 mm below the floor and LAP into the side wall
#      so the divider fuses with a real volumetric overlap ----
z_low = FLOOR - 2.0
slope = (R_RIM_IN - R_FLOOR) / (H - FLOOR)          # 7 / 18
r_low = R_FLOOR - (FLOOR - z_low) * slope + LAP
cavity = revolve_profile([
    (0.0, z_low),
    (r_low, z_low),
    (R_RIM_IN + LAP, H),
    (R_RIM_IN + LAP, H + 4.0),
    (0.0, H + 4.0),
])

# ---- divider wall: slab clipped to the cavity (ends follow the sloped wall) ----
divider = (cq.Workplane("XY")
           .box(2 * (R_RIM + 2), DIV_Y1 - DIV_Y0, DIV_TOP, centered=(True, True, False))
           .translate((0.0, 0.5 * (DIV_Y0 + DIV_Y1), 0.0))
           .intersect(cavity))

result = shell.union(divider)