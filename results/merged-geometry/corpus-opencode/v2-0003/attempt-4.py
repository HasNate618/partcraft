import cadquery as cq

# ---- dimensions (mm) ----
W        = 400.0      # backplate width
H        = 80.0       # backplate height
T        = 6.0        # backplate thickness
PEG_R    = 6.0        # hook shank radius
BALL_R   = 7.5        # 15 mm ball tip
REACH    = 70.0       # hook projection measured perpendicular to the plate
TILT     = 15.0       # hook up-tilt angle (deg)
SCREW_X  = 175.0      # 350 mm apart  -> +/-175
HOLE_R   = 2.5        # 5 mm clearance hole
CSK_R    = 5.0        # countersink OD (90 deg included)
CSK_D    = 2.5        # countersink depth

# ---- backplate: stadium shape, rounded (semicircular) ends ----
plate = cq.Workplane("XY").slot2D(W, H).extrude(T)
# soften the front/back perimeter for a hand-worked timber look
plate = plate.faces(">Z").edges().fillet(1.5).faces("<Z").edges().fillet(1.5)
# rotate so thickness runs along +Y (y = 0..6) and height along Z
plate = plate.rotate((0, 0, 0), (1, 0, 0), -90)

# ---- hook ----
def make_hook(xpos):
    # axis length so the ball tip sits REACH mm out, perpendicular to the plate
    axis_len = REACH / math.cos(math.radians(TILT))
    ball_c   = axis_len - BALL_R
    flare = (
        cq.Workplane("XY")
        .circle(9.0)
        .workplane(offset=8.0)
        .circle(PEG_R)
        .loft()
    )
    shaft = (
        cq.Workplane("XY")
        .workplane(offset=-4.0)          # buried 4 mm into the plate
        .circle(PEG_R)
        .extrude(4.0 + ball_c)
    )
    ball = cq.Workplane("XY").workplane(offset=ball_c).sphere(BALL_R)
    hook = flare.union(shaft).union(ball)
    # local +Z  ->  (0, cos15, sin15) : rotate about X by -(90-TILT)
    hook = hook.rotate((0, 0, 0), (1, 0, 0), -(90.0 - TILT))
    return hook.translate((xpos, T, 0.0))

part = plate
for x in (-120.0, -40.0, 40.0, 120.0):
    part = part.union(make_hook(x))

# ---- countersunk mounting holes in the front face ----
cutters = []
for x in (-SCREW_X, SCREW_X):
    cutters.append(
        cq.Solid.makeCylinder(HOLE_R, 10.0, cq.Vector(x, -2.0, 0.0), cq.Vector(0, 1, 0))
    )
    cutters.append(
        cq.Solid.makeCone(CSK_R, HOLE_R, CSK_D, cq.Vector(x, T, 0.0), cq.Vector(0, -1, 0))
    )

for c in cutters:
    part = part.cut(c)

result = part