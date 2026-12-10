import cadquery as cq

# ---------------- dimensions (mm) ----------------
W        = 34.0     # part width  (Y, side-to-side in use)
FL_X0    = -36.0    # mounting flange rear edge
FL_X1    =  22.0    # flange front edge (flush with arm outer face)
FL_T     =   7.0    # flange thickness
ARM_X0   =  10.0    # arm inner face
ARM_X1   =  22.0    # arm outer face
CX, CZ   =  32.0, -44.0   # centre of the 180 deg hook bend
R_IN     =  10.0    # inner radius of the hook saddle
R_OUT    =  22.0    # outer radius of the bend
TIP_TOP  = -30.0    # top of the straight part of the upturned tip
FILLET_R =   5.0    # arm-to-flange blend
SCREW_X  = (-28.0, -3.0)   # two M4 countersunk screws
SCREW_Y  = W / 2.0
HOLE_D   = 4.5      # M4 clearance
CSK_D    = 9.0      # M4 countersunk head dia


def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


def ycyl(r, x, z, h=W):
    return cq.Solid.makeCylinder(r, h, cq.Vector(x, 0.0, z), cq.Vector(0, 1, 0))


# ---- flat mounting flange that screws to the desk underside ----
flange = box(FL_X0, FL_X1, 0.0, W, -FL_T, 0.0)

# ---- vertical arm hanging from the flange ----
arm = box(ARM_X0, ARM_X1, 0.0, W, CZ, -FL_T)

# ---- 180 deg bottom bend (lower half of an annulus) ----
ring = ycyl(R_OUT, CX, CZ).cut(ycyl(R_IN, CX, CZ))
ring = ring.cut(box(CX - 80.0, CX + 80.0, -1.0, W + 1.0, CZ, CZ + 80.0))

# ---- upturned tip that stops the headband sliding off ----
tip_bar = box(CX + R_IN, CX + R_OUT, 0.0, W, CZ, TIP_TOP)
tip_cap = ycyl((R_OUT - R_IN) / 2.0, CX + (R_IN + R_OUT) / 2.0, TIP_TOP)

part = flange.fuse(arm, ring, tip_bar, tip_cap).clean()
part = cq.Workplane("XY").add(part)

# ---- blend the sharp inside corner where the arm leaves the flange ----
try:
    part = part.edges(
        cq.selectors.BoxSelector(
            (ARM_X0 - 1.0, -1.0, -FL_T - 1.5),
            (ARM_X0 + 1.0, W + 1.0, -FL_T + 1.0),
        )
    ).fillet(FILLET_R)
except Exception:
    pass

# ---- countersunk mounting holes (heads recessed in the underside) ----
for sx in SCREW_X:
    part = part.cut(
        cq.Solid.makeCylinder(
            HOLE_D / 2.0, 12.0, cq.Vector(sx, SCREW_Y, -FL_T), cq.Vector(0, 0, 1)
        )
    )
    part = part.cut(
        cq.Solid.makeCone(
            CSK_D / 2.0,
            HOLE_D / 2.0,
            (CSK_D - HOLE_D) / 2.0,
            cq.Vector(sx, SCREW_Y, -FL_T),
            cq.Vector(0, 0, 1),
        )
    )

result = part