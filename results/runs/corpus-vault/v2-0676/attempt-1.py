import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 158.0, 86.0, 26.0     # overall length, width, height
BOT     = 3.0                   # floor thickness
WALL    = 4.0                   # outer wall thickness
N       = 6                     # number of pen channels
SLOT    = 11.0                  # channel width
DIV     = 2.4                   # divider thickness
DIVH    = 20.0                  # divider height above floor
CR      = 10.0                  # outer corner radius

CAV_L = L - 2 * WALL
CAV_W = W - 2 * WALL
PITCH = SLOT + DIV
assert abs(N * SLOT + (N - 1) * DIV - CAV_W) < 1e-9, "channel maths"

# ---------------- outer shell with cavity ----------------
outer = (cq.Workplane("XY").rect(L, W).extrude(H)
         .edges("|Z").fillet(CR))

cavity = (cq.Workplane("XY").rect(CAV_L, CAV_W).extrude(H + BOT)
          .edges("|Z").fillet(CR - WALL)
          .translate((0, 0, BOT)))

part = outer.cut(cavity)

# ---------------- dividers ----------------
centers = [(i - (N - 1) / 2.0) * PITCH for i in range(N)]
div_ys = [(centers[i] + centers[i + 1]) / 2.0 for i in range(N - 1)]

for y in div_ys:
    d = (cq.Workplane("XY").box(CAV_L + 2.0, DIV, DIVH)
         .edges(">Z").fillet(0.6)
         .translate((0, y, BOT + DIVH / 2.0)))
    part = part.union(d)

# ---------------- drain / vent holes ----------------
pts = [(x, y) for y in centers for x in (-50.0, 0.0, 50.0)]
holes = (cq.Workplane("XY").pushPoints(pts).circle(2.0).extrude(6.0)
         .translate((0, 0, -1.0)))
part = part.cut(holes)

# ---------------- soften edges ----------------
part = part.faces(">Z").edges().fillet(1.0)
part = part.faces("<Z").edges().fillet(0.8)

result = part