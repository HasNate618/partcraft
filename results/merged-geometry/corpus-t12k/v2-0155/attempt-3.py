import cadquery as cq

# ---------------------------------------------------------------
# Teapot drip stand: shallow dish with a central well, fluted
# outer wall and a pour-off lip so collected tea can be emptied.
# ---------------------------------------------------------------
R_OUT  = 80.0   # outer radius (160 mm dia)
R_IN   = 68.0   # inner bowl radius
H      = 12.0   # overall height
FLOOR  = 4.0    # floor thickness (top of floor at z = FLOOR)

# ---- main body -------------------------------------------------
body = cq.Workplane("XY").circle(R_OUT).extrude(H)
body = body.edges(">Z").chamfer(1.5)      # top outer edge
body = body.edges("<Z").chamfer(1.5)      # bottom outer edge (keeps base flat)

# ---- bowl cavity, with a filleted wall/floor transition --------
cav = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .circle(R_IN)
    .extrude(H + 2.0)
    .edges("<Z")
    .fillet(5.0)
)
result = body.cut(cav)

# ---- shallow central well (cone, extended up into the void) ----
well_h = 2.1
well_r_top = 26.0 * well_h / 1.6
well = cq.Solid.makeCone(0.0, well_r_top, well_h).translate(
    cq.Vector(0, 0, 2.4 + well_h / 2.0)
)
result = result.cut(well)

# ---- vertical flutes on the outer wall -------------------------
N = 18
for i in range(N):
    ang = (i + 0.5) * 360.0 / N
    f = (
        cq.Workplane("XY")
        .workplane(offset=2.5)
        .center(R_OUT + 7.0, 0.0)
        .circle(9.0)
        .extrude(12.0)
    )
    f = f.rotate((0, 0, 0), (0, 0, 1), ang)
    result = result.cut(f)

# ---- pour-off lip / spout rest at +X ---------------------------
lip = cq.Solid.makeCylinder(
    7.0, 45.0, cq.Vector(55.0, 0.0, 13.0), cq.Vector(1.0, 0.0, 0.0)
)
result = result.cut(lip)

result = result.clean()