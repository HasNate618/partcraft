import cadquery as cq

# ---------------------------------------------------------------
# Floor wheel-chock bike stand:  the front (or rear) wheel rolls
# in from the open rear end, drops into a 50 deg V-cradle and is
# gripped between two tall side walls, stopped by a front cross wall.
# Printed flat on its base, no supports.
# ---------------------------------------------------------------
L       = 220.0   # length along the rolling direction (X)
WB      = 110.0   # base width (Y)
TB      = 7.0     # base plate thickness
SLOT_H  = 26.0    # half width of the wheel slot  (52 mm slot)
WT      = 8.0     # side wall thickness
FLOOR   = 24.0    # z where the V cradle meets the side walls
WALL_HI = 78.0    # side wall height at the front
WALL_LO = 32.0    # side wall height at the rear entry
RAMP_X  = -40.0   # x where the wall top stops rising
XCROSS  = 100.0   # x of the front stop wall inner face
RUN     = (FLOOR - TB) / 1.1917535926   # 50 deg cradle flanks

# ---- base plate ----
base = (cq.Workplane("XY")
        .box(L, WB, TB, centered=(True, True, False))
        .edges("|Z").fillet(12.0))

# ---- V cradle floor between the walls ----
fill = (cq.Workplane("XY")
        .box(L, 2 * SLOT_H, FLOOR - TB, centered=(True, True, False))
        .translate((0, 0, TB)))
vcut = (cq.Workplane("YZ")
        .polyline([(-SLOT_H, FLOOR), (SLOT_H, FLOOR),
                   (SLOT_H - RUN, TB), (-SLOT_H + RUN, TB)])
        .close().extrude(L + 20).translate((-(L + 20) / 2, 0, 0)))
fill = fill.cut(vcut)

# ---- side walls (sloped top: low entry, full height at the front) ----
wallpts = [(-L / 2, TB), (L / 2, TB), (L / 2, WALL_HI),
           (RAMP_X, WALL_HI), (-L / 2, WALL_LO)]
wall = (cq.Workplane("XZ").polyline(wallpts).close().extrude(WT)
        .translate((0, SLOT_H + WT, 0)))
wall2 = wall.mirror("XZ")

# ---- front stop wall closing the slot ----
cross = (cq.Workplane("XY")
         .box(L / 2 - XCROSS, 2 * SLOT_H, WALL_HI - TB, centered=(True, True, False))
         .translate(((XCROSS + L / 2) / 2, 0, TB)))

# ---- stiffening buttresses on the outside of the walls ----
ribs = []
for xs in (-70.0, 30.0):
    for s in (1, -1):
        ribs.append(cq.Workplane("XY")
                    .box(12, 17, 40, centered=(True, True, False))
                    .translate((xs, s * (SLOT_H + WT + 8.5), TB)))

result = base.union(fill).union(wall).union(wall2).union(cross)
for r in ribs:
    result = result.union(r)
result = result.clean()