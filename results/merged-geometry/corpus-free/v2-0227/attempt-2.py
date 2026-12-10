import cadquery as cq

# ---------- parameters (mm) ----------
L, W, H  = 140.0, 100.0, 110.0     # outer footprint / height
T        = 3.0                     # wall thickness
BT       = 3.0                     # floor thickness
R_OUT    = 12.0                    # outer corner radius
R_IN     = R_OUT - T               # inner corner radius
COLLAR_H = 8.0                     # height of flared rim
FLARE    = 2.0                     # rim flare per side
R_TOP    = 1.2                     # top edge rounding


def rrect_wire(length, width, r, z):
    """Rounded-rectangle wire lying in the plane Z = z."""
    tmp = (
        cq.Workplane("XY")
        .workplane(offset=z)
        .rect(length, width)
        .extrude(0.6)
        .edges("|Z")
        .fillet(r)
    )
    return tmp.faces(">Z").val().outerWire()


# ---------- 1. outer skin: straight walls + flared rim ----------
w_bot  = rrect_wire(L, W, R_OUT, 0.0)
w_mid  = rrect_wire(L, W, R_OUT, H - COLLAR_H)
w_top  = rrect_wire(L + 2 * FLARE, W + 2 * FLARE, R_OUT + FLARE, H)

shell = cq.Workplane(obj=cq.Solid.makeLoft([w_bot, w_mid, w_top], ruled=True))

# ---------- 2. inner cavity (filleted floor corner) ----------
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

# ---------- 3. finger grip slots through both long walls ----------
slots = (
    cq.Workplane("XZ")
    .center(0, H - 30)
    .slot2D(34, 11)
    .extrude(120, both=True)
)
shell = shell.cut(slots)

# ---------- 4. soften edges ----------
shell = shell.faces(">Z").edges().fillet(R_TOP)    # rim comfort
shell = shell.faces("<Z").edges().chamfer(1.5)     # elephant-foot relief

result = shell