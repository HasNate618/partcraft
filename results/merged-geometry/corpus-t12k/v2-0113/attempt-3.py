import cadquery as cq
import math

# ------------------------------------------------------------------
#  Washing-line prop head.  Prints socket-down, fork-up, no supports.
#  The socket takes a standard 25 mm timber dowel / broom handle,
#  which supplies the length; the head carries and cradles the line.
# ------------------------------------------------------------------
BORE_R      = 12.7          # 25.4 mm bore -> 25 mm dowel
SOCKET_Z    = 80.0          # depth of parallel bore
PIN_Z       = 45.0          # cross-pin hole height
PIN_R       = 3.25

ARM_ROOT    = (-4.0, 122.0)  # (x, z) arm root centre
ARM_TIP     = (20.0, 197.0)  # (x, z) arm tip centre
ARM_ROOT_R  = 7.5
ARM_TIP_R   = 5.0

dx = ARM_TIP[0] - ARM_ROOT[0]
dz = ARM_TIP[1] - ARM_ROOT[1]
ARM_LEN  = math.hypot(dx, dz)
ARM_TILT = math.degrees(math.atan2(dx, dz))

def cyl(r, h, z):
    return cq.Solid.makeCylinder(r, h, pnt=cq.Vector(0, 0, z), dir=cq.Vector(0, 0, 1))

def cone(r1, r2, h, z):
    return cq.Solid.makeCone(r1, r2, h, pnt=cq.Vector(0, 0, z), dir=cq.Vector(0, 0, 1))

def fuse(solids):
    wp = cq.Workplane("XY")
    for s in solids:
        wp = wp.add(s)
    return wp.combine().val()

# ---------------- outer shape ----------------
outer = [
    cyl(21.0, 4.0, 0.0),                       # socket base flange, z 0..4
    cone(21.0, 17.0, 83.0, 3.0),               # tapered socket wall, z 3..86
    cone(17.0, 12.0, 16.0, 85.0),              # shoulder into the neck, z 85..101
    cyl(12.0, 36.0, 99.0),                     # neck, z 99..135
    cyl(14.0, 8.0, 134.0),                     # fork base collar, z 134..142
]

# ---------------- Y-fork arms ----------------
for sign in (1, -1):
    outer.append(
        cq.Solid.makeCone(ARM_ROOT_R, ARM_TIP_R, ARM_LEN,
                          pnt=cq.Vector(0, 0, 0), dir=cq.Vector(0, 0, 1))
        .rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), sign * ARM_TILT)
        .translate(cq.Vector(sign * ARM_ROOT[0], 0, ARM_ROOT[1]))
    )

body = fuse(outer)

# ---------------- hollow socket (lead-in + bore + drill point) ----------------
cutters = [
    cone(BORE_R + 1.0, BORE_R, 3.0, 0.0),      # lead-in chamfer
    cyl(BORE_R, 78.0, 2.0),                    # parallel bore, z 2..80
    cone(BORE_R, 0.4, 12.0, 79.0),             # self-supporting conical seat
    # cross hole for a locking pin / screw
    cq.Solid.makeCylinder(PIN_R, 60.0,
                          pnt=cq.Vector(0, -30, PIN_Z),
                          dir=cq.Vector(0, 1, 0)),
]

result = body.cut(fuse(cutters)).clean()