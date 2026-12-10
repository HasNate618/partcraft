import cadquery as cq

S = 100.0            # outer cube
wall = 3.0
base = 5.0
drain_d = 8.0
F = 4.0              # global fillet radius

rim_t = 13.0         # rim wall thickness (local thickening so a 5 mm groove fits)
rim_z = 86.0         # z where the rim band begins
cav = S - 2 * wall   # 94  main cavity
rim_cav = S - 2 * rim_t  # 74  rim opening
taper_h = (cav - rim_cav) / 2.0   # 10 mm -> 45 deg internal transition
taper_z0 = rim_z - taper_h        # 76

groove_w = 5.0
groove_d = 10.0
g_out = S - 2 * 5.0            # 90 square -> 5 mm outer land (4 mm fillet + 1 mm flat)
g_in = g_out - 2 * groove_w    # 80 square  -> leaves a 3 mm inner lip

# ---------- outer body ----------
body = cq.Workplane("XY").box(S, S, S, centered=(True, True, False))
body = body.edges("|Z").fillet(F)          # vertical corners
body = body.faces("<Z").edges().fillet(F)  # bottom rim
body = body.faces(">Z").edges().fillet(F)  # top rim

# ---------- main cavity (open top) ----------
cav_solid = (
    cq.Workplane("XY")
    .workplane(offset=base)
    .rect(cav, cav)
    .extrude(taper_z0 - base)
)
cav_solid = cav_solid.edges("|Z").fillet(1.0)
cav_solid = cav_solid.faces("<Z").edges().fillet(4.0)   # concave floor fillet in part

# ---------- 45 deg internal transition up to the rim ----------
taper_solid = (
    cq.Workplane("XY")
    .workplane(offset=taper_z0)
    .rect(cav, cav)
    .workplane(offset=taper_h)
    .rect(rim_cav, rim_cav)
    .loft()
)

# ---------- rim opening ----------
rim_solid = (
    cq.Workplane("XY")
    .workplane(offset=rim_z)
    .rect(rim_cav, rim_cav)
    .extrude(S - rim_z + 5.0)
)

cutter = cav_solid.union(taper_solid).union(rim_solid)
body = body.cut(cutter)

# ---------- rim recess: 5 mm wide x 10 mm deep ring groove ----------
groove = (
    cq.Workplane("XY")
    .workplane(offset=S - groove_d)
    .rect(g_out, g_out)
    .extrude(groove_d + 5.0)
    .cut(
        cq.Workplane("XY")
        .workplane(offset=S - groove_d)
        .rect(g_in, g_in)
        .extrude(groove_d + 5.0)
    )
)
body = body.cut(groove)

# ---------- centred drain hole ----------
drain = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .circle(drain_d / 2.0)
    .extrude(base + 2.0)
)
body = body.cut(drain)

result = body