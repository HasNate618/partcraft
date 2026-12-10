import cadquery as cq

# ---------------- dimensions (mm) ----------------
T = 6.0            # material thickness (legs and top bridge)
GAP = 42.0         # inner clearance for the door (fits 35-40 mm doors)
W = 34.0           # width of the bracket across the door
FRONT_LEN = 100.0  # how far the front leg hangs down
REAR_LEN = 60.0    # how far the rear leg hangs down
BAR_R = 7.0        # hook bar radius (14 mm bar)

X_IF = 0.0         # front leg inner face  (= front face of door)
X_OF = -T          # front leg outer face
X_IR = GAP         # rear leg inner face
X_OR = GAP + T     # rear leg outer face
Z_TOP = 6.0        # top of the bridge (= 6 mm above the door top)

# ---------------- bracket body (side profile, extruded across the door width)
prof = (
    cq.Workplane("XZ")
    .moveTo(X_OF, Z_TOP)
    .lineTo(X_OR, Z_TOP)
    .lineTo(X_OR, -REAR_LEN)
    .lineTo(X_IR, -REAR_LEN)
    .lineTo(X_IR, 0.0)
    .lineTo(X_IF, 0.0)
    .lineTo(X_IF, -FRONT_LEN)
    .lineTo(X_OF, -FRONT_LEN)
    .close()
)
body = prof.extrude(W / 2.0, both=True)
body = body.edges("|Y").fillet(2.0)

# ---------------- coat hook: 14 mm round bar swept in the XZ plane
z0 = -72.0                       # height of the horizontal run of the hook
R1 = 18.0                        # main elbow radius
R2 = 10.0                        # small upturn radius
x_out = -48.0                    # outer extreme of the hook
mid1 = (-42.73, -66.73)          # arc through-point, elbow
mid2 = (-45.07, -36.93)          # arc through-point, upturned tip

hook_path = (
    cq.Workplane("XZ")
    .moveTo(-2.0, z0)
    .lineTo(-30.0, z0)
    .threePointArc(mid1, (x_out, z0 + R1))
    .lineTo(x_out, z0 + R1 + 10.0)
    .threePointArc(mid2, (x_out + R2, z0 + R1 + 10.0 + R2))
)

hook = (
    cq.Workplane(cq.Plane(origin=(-2.0, 0, z0), xDir=(0, 1, 0), normal=(-1, 0, 0)))
    .circle(BAR_R)
    .sweep(hook_path)
)
# rounded tip
hook = hook.union(cq.Workplane("XY").workplane(offset=0).center(0, 0).circle(0))  # placeholder no-op
tip = cq.Solid.makeSphere(BAR_R, cq.Vector(x_out + R2, 0, z0 + R1 + 10.0 + R2), angleDegrees1=-90, angleDegrees2=90, angleDegrees3=360)
hook = hook.union(cq.Workplane(obj=tip))

part = body.union(hook).clean()

# ---------------- lay the part on its side for printing (U profile flat on the bed)
part = part.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 90)
part = part.translate((0, 0, W / 2.0))

result = part