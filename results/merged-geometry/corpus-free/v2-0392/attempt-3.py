import cadquery as cq

L = 200.0      # overall length (X)
W = 120.0      # overall width  (Y)
H = 12.0       # rim height     (Z)
t = 2.0        # wall, floor and divider thickness
R = 1.5        # main fillet radius

# ---------------- outer shell ----------------
shell = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))   # z: 0 .. 12
shell = shell.edges("|Z").fillet(R)              # outer vertical corners
shell = shell.faces("<Z").edges().fillet(R)      # bottom perimeter
shell = shell.faces(">Z").edges().fillet(R)      # top rim, outer edge

# ---------------- slot pockets ----------------
inner_len = L - 2 * t                            # 196
half_in = (W - 2 * t) / 2.0                      # 58 -> divider from -1 .. +1

def slot(y0, y1):
    w = y1 - y0
    tool = (cq.Workplane("XY")
            .box(inner_len, w, H + 5, centered=(True, True, False))
            .translate((0, (y0 + y1) / 2.0, t)))    # bottom of cut at z = 2
    tool = tool.edges("|Z").fillet(R)               # pocket plan corners
    tool = tool.faces("<Z").edges().fillet(R)       # pocket floor fillet
    return tool

slot_front = slot(1.0, half_in)                     # +y pocket
slot_back = slot(-half_in, -1.0)                    # -y pocket

part = shell.cut(slot_front).cut(slot_back)

# ---------------- top edges of the pockets (2 mm land left after 1.5 outer round) ----
sel_f = cq.selectors.BoxSelector((-L / 2, 0.9, H - 0.25), (L / 2, half_in + 0.15, H + 0.25))
sel_b = cq.selectors.BoxSelector((-L / 2, -half_in - 0.15, H - 0.25), (L / 2, -0.9, H + 0.25))
part = part.edges(sel_f).fillet(0.4)
part = part.edges(sel_b).fillet(0.4)

result = part

print("volume", result.val().Volume())