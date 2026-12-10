import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 320.0, 230.0, 45.0        # outer footprint / height
WALL, FLOOR_T, PART = 3.0, 3.0, 2.4  # wall, floor, partition thickness
R_OUT, R_BOT, CH_TOP = 14.0, 2.0, 0.8
R_IN = R_OUT - WALL

IX = L / 2 - WALL   # interior half length
IY = W / 2 - WALL   # interior half width

# ---------------- outer shell ----------------
outer = (cq.Workplane("XY")
         .box(L, W, H, centered=(True, True, False))
         .edges("|Z").fillet(R_OUT)
         .faces("<Z").edges().fillet(R_BOT))

cavity = (cq.Workplane("XY")
          .box(L - 2 * WALL, W - 2 * WALL, H + 20, centered=(True, True, False))
          .edges("|Z").fillet(R_IN)
          .translate((0, 0, FLOOR_T)))

body = outer.cut(cavity)


# ---------------- compartment layout ----------------
def pockets(x0, x1, n):
    """n equal pockets between x0 and x1, separated by PART thick dividers."""
    w = (x1 - x0 - (n - 1) * PART) / n
    return [(x0 + i * (w + PART), x0 + i * (w + PART) + w) for i in range(n)]


# bands measured in Y from the back (+Y) towards the front, with pocket counts
bands = []
y = IY
for h, n in [(64.0, 1), (64.0, 2), (50.0, 4), (38.8, 6)]:
    bands.append((y - h, y, n))
    y -= h + PART

cutters = []
for (y0, y1, n) in bands:
    for (x0, x1) in pockets(-IX, IX, n):
        cutters.append((x0, x1, y0, y1))

tool = None
for (x0, x1, y0, y1) in cutters:
    b = (cq.Workplane("XY")
         .box(x1 - x0, y1 - y0, H, centered=(True, True, False))
         .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, FLOOR_T)))
    tool = b if tool is None else tool.union(b)

body = body.cut(tool)

# soften the top rim
body = body.faces(">Z").edges().chamfer(CH_TOP)

result = body