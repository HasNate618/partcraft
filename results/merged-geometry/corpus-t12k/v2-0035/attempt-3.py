import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_W, PLATE_H, PLATE_T = 40.0, 54.0, 7.0   # wall plate: width(X), height(Z), thickness(Y)
HOOK_W, HOOK_T            = 20.0, 14.0        # hook bar: width across X, thickness in bend plane
R_BEND, Y_BEND, SWEEP     = 13.0, 20.0, 120.0 # bend radius, arm length, upturn angle
HOLE_D, CSK_D, HOLE_Z     = 4.5, 9.0, 19.0    # screw hole / countersink / hole spacing

# ---------------- wall plate ----------------
plate = (cq.Workplane("XY")
         .box(PLATE_W, PLATE_T, PLATE_H)
         .translate((0, PLATE_T / 2, 0))
         .edges("|Y").fillet(6.0))

# ---------------- straight arm ----------------
arm = (cq.Workplane("XY")
       .box(HOOK_W, Y_BEND, HOOK_T)
       .translate((0, Y_BEND / 2, 0)))

# ---------------- upturned bend (revolved about X, then moved into place) ----------------
r_in  = R_BEND - HOOK_T / 2.0
r_out = R_BEND + HOOK_T / 2.0
bend = (cq.Workplane("XZ")
        .moveTo(-HOOK_W / 2, -r_out)
        .lineTo(HOOK_W / 2, -r_out)
        .lineTo(HOOK_W / 2, -r_in)
        .lineTo(-HOOK_W / 2, -r_in)
        .close()
        .revolve(SWEEP, (0, 0), (1, 0))
        .translate((0, Y_BEND, R_BEND)))

hook = plate.union(arm).union(bend)

# ---------------- blend where the hook grows out of the plate ----------------
hook = hook.edges(cq.selectors.BoxSelector((-11, 6.4, -8), (11, 7.6, 8))).fillet(3.0)

# ---------------- rounded hook tip ----------------
tip = hook.faces(cq.selectors.NearestToPointSelector((0, Y_BEND + R_BEND * 0.866, R_BEND + R_BEND * 0.5)))
hook = tip.fillet(3.0)

# ---------------- countersunk screw holes ----------------
for z in (HOLE_Z, -HOLE_Z):
    thru = cq.Solid.makeCylinder(HOLE_D / 2.0, 12.0, (0, -2.0, z), (0, 1, 0))
    csk  = cq.Solid.makeCone(HOLE_D / 2.0, CSK_D / 2.0, 2.5, (0, PLATE_T - 2.5, z), (0, 1, 0))
    hook = hook.cut(thru).cut(csk)

result = hook