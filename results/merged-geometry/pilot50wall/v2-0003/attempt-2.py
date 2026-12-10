import cadquery as cq

# ---------------- backplate ----------------
W      = 400.0    # overall width  (X)
H      = 100.0    # overall height (Y)
T      = 6.0      # plate thickness (Z)
END_R  = 25.0     # rounded ends (2D corner radius)
EDGE_R = 1.5      # soft round on the front face perimeter

# ---------------- hooks --------------------
PROJ    = 70.0    # projection of hook from the plate FRONT face
ROD_R   = 5.0     # hook rod radius (10 mm rod)
BALL_R  = 7.5     # 15 mm ball tip
ELBOW_R = 20.0    # centre-line bend radius
RISE    = 15.0    # straight up-turn above the bend
HOOK_X  = (-150.0, -50.0, 50.0, 150.0)

SCREW_D   = 5.0
SCREW_CSK = 10.0
SCREW_X   = 350.0 / 2.0   # 350 mm apart

# derived Z levels (plate sits from z=0 .. z=6, front face at z=6)
Z_FACE    = T
Z_BALL    = Z_FACE + (PROJ - BALL_R)   # 68.5  -> ball surface reaches 70 mm off the face
Z_ARM_END = Z_BALL - ELBOW_R           # 48.5  -> where the straight arm meets the bend


def make_hook(x):
    """One coat hook, built from rod primitives + a quarter-torus elbow."""
    # straight arm, buried 5 mm into the plate (starts at z=1, never leaves the back face)
    arm = cq.Solid.makeCylinder(ROD_R, Z_ARM_END - 1.0,
                                cq.Vector(x, 0.0, 1.0), cq.Vector(0, 0, 1))

    # elbow : quarter of a torus (ring in the YZ plane, axis along X)
    torus = cq.Solid.makeTorus(ELBOW_R, ROD_R,
                               cq.Vector(x, ELBOW_R, Z_ARM_END), cq.Vector(1, 0, 0))
    # keep only the quarter y <= ELBOW_R and z >= Z_ARM_END
    keep = (cq.Workplane("XY")
            .box(60.0, 1020.0, 1100.0, centered=False)
            .translate((x - 30.0, -1000.0, Z_ARM_END)).val())
    elbow = torus.intersect(keep)

    # rising straight section
    riser = cq.Solid.makeCylinder(ROD_R, RISE + 1.0,
                                  cq.Vector(x, ELBOW_R - 1.0, Z_BALL), cq.Vector(0, 1, 0))

    # ball tip
    ball = cq.Solid.makeSphere(BALL_R, cq.Vector(x, ELBOW_R + RISE, Z_BALL))

    return arm.fuse(elbow).fuse(riser).fuse(ball).clean()


# ---------------- plate with rounded ends, soft front edge, csk holes ----------
plate = (cq.Workplane("XY")
         .rect(W, H)
         .extrude(T)
         .edges("|Z").fillet(END_R)
         .faces(">Z").edges().fillet(EDGE_R)
         .faces(">Z").workplane()
         .pushPoints([(-SCREW_X, 0.0), (SCREW_X, 0.0)])
         .cskHole(SCREW_D, SCREW_CSK, 90))

# ---------------- assemble ----------------
solid = plate.val()
for hx in HOOK_X:
    solid = solid.fuse(make_hook(hx))
solid = solid.clean()

solids = solid.Solids()
result = solids[0] if len(solids) == 1 else solid