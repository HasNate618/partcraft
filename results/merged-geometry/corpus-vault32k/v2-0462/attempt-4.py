import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W = 220.0             # overall width  (X)
D = 160.0             # overall depth  (Y)
BASE_T = 8.0          # base plate thickness
WALL = 6.0            # wall thickness (lip, cheeks, backrest)
LIP_H = 12.0          # front lip height above the base top
CHEEK_BACK_H = 90.0   # cheek height at the rear (from ground)
CHEEK_FRONT_H = 20.0  # cheek height at the front (from ground)
BR_H = 180.0          # backrest vertical height above the base top
BR_ANG = 60.0         # backrest angle from the horizontal
Y_BR_BASE = 20.0      # Y where the backrest front face meets the base top
SLOT_W = 8.0
SLOT_L = 30.0
FILLET_R = 4.0

TAN = math.tan(math.radians(BR_ANG))
SIN = math.sin(math.radians(BR_ANG))
COS = math.cos(math.radians(BR_ANG))

# ---------------- base ----------------
base = cq.Workplane("XY").box(W, D, BASE_T, centered=(True, False, False))

# ---------------- front lip (12 mm proud of the base top, full width) ----------------
lip = (cq.Workplane("XY")
       .box(W, WALL, LIP_H, centered=(True, False, False))
       .translate((0.0, 0.0, BASE_T)))

# ---------------- side cheeks: wedge 90 mm rear -> 20 mm front, 6 mm thick ----------------
prof = [(0.0, 0.0), (D, 0.0), (D, CHEEK_BACK_H), (0.0, CHEEK_FRONT_H)]
cheek = cq.Workplane("YZ").polyline(prof).close().extrude(WALL)
left = cheek.translate((-W / 2.0, 0.0, 0.0))
right = cheek.translate((W / 2.0 - WALL, 0.0, 0.0))

# ---------------- backrest: 6 mm plate, 60 deg from horizontal, 180 above base top ----------------
z_top = BASE_T + BR_H
y_fb = Y_BR_BASE - BASE_T / TAN          # front face at Z = 0
y_ft = Y_BR_BASE + BR_H / TAN            # front face at the top
y_rt = y_ft + WALL * SIN                 # rear face top corner
z_rt = z_top - WALL * COS
y_rb = y_rt - z_rt / TAN                 # rear face at Z = 0
br_prof = [(y_fb, 0.0), (y_ft, z_top), (y_rt, z_rt), (y_rb, 0.0)]
backrest = (cq.Workplane("YZ").polyline(br_prof).close()
            .extrude(W).translate((-W / 2.0, 0.0, 0.0)))

# ---------------- assembly ----------------
stand = base.union(lip).union(left).union(right).union(backrest).clean()

# ---------------- 8 mm cable slot through the base rear ----------------
slot_y0 = D - 4.0 - SLOT_L
slot = (cq.Workplane("XY")
        .box(SLOT_W, SLOT_L, BASE_T + 6.0, centered=(True, False, False))
        .translate((0.0, slot_y0, -3.0)))
stand = stand.cut(slot)

# ---------------- 4 mm fillets on the vertical corner edges ----------------
def is_corner(e):
    c = e.Center()
    return (abs(abs(c.x) - W / 2.0) < 0.5
            and (abs(c.y) < 0.5 or abs(c.y - D) < 0.5))

stand = stand.edges("|Z").filter(is_corner).fillet(FILLET_R)

result = stand