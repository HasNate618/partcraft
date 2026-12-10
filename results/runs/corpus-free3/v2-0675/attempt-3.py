import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 240.0, 200.0, 44.0        # outer footprint / height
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


# --- front zone: two full-length slots for cutlery / long utensils ---
cutters = []
bands = [(-IY, -43.4, 1),          # front long slot
         (-41.0, 12.6, 1),         # middle long slot
         (15.0, IY, 3)]            # back zone, three pockets
for (y0, y1, n) in bands:
    for (x0, x1) in pockets(-IX, IX, n):
        cutters.append((x0, x1, y0, y1))

# --- split the left back pocket into two shallow bins for small items ---
back_left = pockets(-IX, IX, 3)[0]
cutters = [c for c in cutters if c != (back_left[0], back_left[1], 15.0, IY)]
cutters.append((back_left[0], back_left[1], 15.0, 55.0))
cutters.append((back_left[0], back_left[1], 57.4, IY))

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