import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 80.0     # overall bracket width  (X)
GAP      = 40.0     # internal gap for the door (Y)
T        = 4.0      # wall thickness
H        = 90.0     # overall height
BACK_H   = 56.0     # back plate length below the top plate
HOOK_R   = 4.0      # hook peg radius (8 mm dia)
HOOK_CC  = 25.0     # hook centre-to-centre spacing
HOOK_Z   = -70.0    # hook arm axis height
HOOK_PRJ = 20.0     # projection forward of the front face
TIP_RISE = 8.0      # upturn of the tip, measured at the arm axis
BEND_R   = 6.0      # bend radius of the upturn
SCREW_D  = 5.0      # thumbscrew hole
SCREW_Z  = -28.0    # thumbscrew hole height


def block(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=(False, False, False))
            .translate((x0, y0, z0)))


# ---------------- U-shaped clamp body ----------------
# front plate: Y -4..0 , back plate: Y 40..44 , top plate: Z -4..0
outer  = block(-W/2, W/2, -T, GAP + T, -H, 0.0)
cavity = block(-W/2 - 1, W/2 + 1, 0.0, GAP, -H, -T)
body   = outer.cut(cavity)

# shorten the back plate
body = body.cut(block(-W/2 - 1, W/2 + 1, GAP - 1, GAP + T + 1, -H, -(BACK_H + T)))

# ---------------- thumbscrew hole + seating pad in the front face ----------------
# local (x, y) of the XZ workplane maps to global (X, Z)
pad = (cq.Workplane("XZ")
       .center(0, SCREW_Z)
       .circle(6.0)
       .extrude(6.0))             # Y 0 .. -6  -> 2 mm proud of the front face

body = body.union(pad)
body = body.cut(
    cq.Workplane(cq.Plane(origin=(0, 2.0, SCREW_Z),
                          xDir=(1, 0, 0), normal=(0, -1, 0)))
    .circle(SCREW_D / 2)
    .extrude(10.0)                # through pad and front plate
)

# ---------------- hooks ----------------
def make_hook(xpos):
    """Peg projecting forward (-Y) from the front plate with an upturned tip."""
    # local path: arm axis on Z=0, starting at Y=0
    y_arc = -(HOOK_PRJ - T + 2.0) + BEND_R      # line ends here
    y_tip = y_arc - BEND_R                      # tip axis
    rise  = TIP_RISE - BEND_R                   # straight run after the arc
    mid_y = y_arc - BEND_R * 0.7071
    mid_z = BEND_R * (1 - 0.7071)

    path = (cq.Workplane("YZ")
            .moveTo(0, 0)
            .lineTo(y_arc, 0)
            .threePointArc((mid_y, mid_z), (y_tip, BEND_R))
            .lineTo(y_tip, TIP_RISE))

    prof = cq.Workplane("XZ").circle(HOOK_R)    # perpendicular to the arm
    h = prof.sweep(path)
    return h.translate((xpos, -2.0, HOOK_Z))

body = body.union(make_hook(-HOOK_CC / 2)).union(make_hook(HOOK_CC / 2))

result = body