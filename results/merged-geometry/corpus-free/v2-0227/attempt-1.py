import cadquery as cq

# ---------- parameters (mm) ----------
L, W, H = 140.0, 100.0, 110.0      # outer footprint / height
T       = 3.0                      # wall thickness
BT      = 3.0                      # floor thickness
R_OUT   = 12.0                     # outer corner radius
R_IN    = R_OUT - T                # inner corner radius
COLLAR_H = 8.0                     # height of the flared rim
FLARE    = 2.0                     # rim flare per side
R_TOP    = 1.2                     # top edge rounding

# ---------- 1. straight-walled body ----------
body = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H - COLLAR_H)
    .edges("|Z")
    .fillet(R_OUT)
)

# ---------- 2. flared rim (lofted collar) ----------
collar = (
    cq.Workplane("XY")
    .workplane(offset=H - COLLAR_H)
    .rect(L, W).vertices().fillet(R_OUT)
    .workplane(offset=COLLAR_H)
    .rect(L + 2 * FLARE, W + 2 * FLARE).vertices().fillet(R_OUT + FLARE)
    .loft()
)

shell = body.union(collar)

# ---------- 3. inner cavity (with filleted floor corner) ----------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=BT)
    .rect(L - 2 * T, W - 2 * T)
    .extrude(H + 5)
    .edges("|Z")
    .fillet(R_IN)
)
cavity = cavity.faces("<Z").edges().fillet(6.0)

shell = shell.cut(cavity)

# ---------- 4. finger grip slots through both long walls ----------
slots = (
    cq.Workplane("XZ")
    .center(0, H - 30)
    .slot2D(34, 11)
    .extrude(120, both=True)
)
shell = shell.cut(slots)

# ---------- 5. soften edges ----------
shell = shell.faces(">Z").edges().fillet(R_TOP)     # rim comfort
shell = shell.faces("<Z").edges().chamfer(1.5)      # elephant-foot relief

result = shell