import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 400.0, 100.0, 90.0      # planter outer length, width, height
TW, TF = 3.0, 4.0                 # wall thickness, floor thickness
R_OUT, R_IN = 6.0, 3.0            # vertical corner radii (outer / inner)
CH_GAP = 42.0                     # hook channel clear width -> 40 mm rail + 2 mm
CH_DEPTH = 60.0                   # vertical depth of the downward channel
HK_T = 3.0                        # hook plate thickness
BR_T = 6.0                        # bridge (channel roof) thickness
HOLE_D = 6.0                      # drain hole diameter
RIM = 1.0                         # top rim edge radius

# ---------------- planter shell ----------------
outer = cq.Workplane("XY").box(L, W, H, centered=(False, False, False))
outer = outer.edges("|Z").fillet(R_OUT)

cavity = (
    cq.Workplane("XY")
    .box(L - 2 * TW, W - 2 * TW, H + 1, centered=(False, False, False))
    .edges("|Z").fillet(R_IN)
    .translate((TW, TW, TF))
)
shell = outer.cut(cavity)
# soften the rim, but leave the outer back edge (y = 0) sharp: the hook bridge
# is joined there, and a fillet would leave a groove along the joint
shell = (
    shell.faces(">Z").edges().filter(lambda e: e.Center().y > 1e-3).fillet(RIM)
)

# ---------------- downward hook channel on the back (y = 0) ----------------
hook = (
    cq.Workplane("XY")
    .box(L, CH_GAP + HK_T, H, centered=(False, False, False))
    .translate((0, -(CH_GAP + HK_T), 0))
)
channel = (
    cq.Workplane("XY")
    .box(L + 2, CH_GAP, H - BR_T + 1, centered=(False, False, False))
    .translate((-1, -CH_GAP, -1))
)
below = (
    cq.Workplane("XY")
    .box(L + 2, CH_GAP + HK_T + 4, H - BR_T - CH_DEPTH + 1, centered=(False, False, False))
    .translate((-1, -(CH_GAP + HK_T) - 2, -1))
)
hook = hook.cut(channel).cut(below)
# round the hook ends to match the planter's corner radius, and ease the
# bridge's outer top edge
hook = hook.edges("|Z").fillet(R_OUT)
hook = (
    hook.faces(">Z").edges().filter(lambda e: e.Center().y < -1e-3).fillet(RIM)
)

body = shell.union(hook)

# ---------------- drain holes in the floor ----------------
body = body.cut(
    cq.Workplane("XY")
    .pushPoints([(50, 50), (150, 50), (250, 50), (350, 50)])
    .circle(HOLE_D / 2)
    .extrude(TF + 2)
    .translate((0, 0, -1))
)

# ---------------- softened rim ----------------
body = body.faces(">Z").edges().fillet(RIM)

result = body