import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 260.0, 180.0, 60.0        # overall width / depth / height
T_TOP, T_SIDE, T_BACK = 6.0, 6.0, 5.0
FR = 3.0                            # fillet radius

SLOT_L, SLOT_W, SLOT_PITCH, N_SLOTS = 20.0, 4.0, 30.0, 8
NOTCH_W, NOTCH_H = 40.0, 25.0       # cable arch: 40 wide, top at 25 high

X_OUT, Y_OUT = W / 2.0, D / 2.0     # 130, 90
X_IN, Y_IN = X_OUT - T_SIDE, Y_OUT - T_BACK   # 124, 85
Z_TOP = H - T_TOP                   # 54

# ---------------- solid blank ----------------
part = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))

# ---------------- open interior: front + bottom open ----------------
cavity = (cq.Workplane("XY")
          .box(W - 2 * T_SIDE, D - T_BACK, H - T_TOP + 5.0, centered=(True, True, False))
          .translate((0, -T_BACK / 2.0, -5.0)))
part = part.cut(cavity)

# ---------------- 20 mm ventilation slots through the top plate ----------------
slot_xs = [(i - (N_SLOTS - 1) / 2.0) * SLOT_PITCH for i in range(N_SLOTS)]
cutters = None
for x in slot_xs:
    c = (cq.Workplane("XY")
         .slot2D(SLOT_W, SLOT_L)                 # 4 wide, 20 long, long axis = X
         .extrude(20.0)
         .rotate((0, 0, 0), (0, 0, 1), 90)       # long axis -> Y (front to back)
         .translate((x, 0, Z_TOP - 2.0)))
    cutters = c if cutters is None else cutters.union(c)
part = part.cut(cutters)

# ---------------- 40 mm cable notch in the rear panel (arched top) ----------------
notch = (cq.Workplane("XZ")
         .moveTo(-NOTCH_W / 2.0, -20.0)
         .lineTo(-NOTCH_W / 2.0, NOTCH_H - NOTCH_W / 2.0)
         .threePointArc((0, NOTCH_H), (NOTCH_W / 2.0, NOTCH_H - NOTCH_W / 2.0))
         .lineTo(NOTCH_W / 2.0, -20.0)
         .close()
         .extrude(20.0, both=True)
         .translate((0, Y_IN + T_BACK / 2.0, 0)))
part = part.cut(notch)

# ---------------- 3 mm fillets ----------------
# 1) outer vertical corner edges
#part = part.edges("|Z").filter(
#    lambda e: abs(abs(e.Center().x) - X_OUT) < 0.01
#).fillet(FR)

# 2) interior concave joints (plate<->sides, plate<->back, back<->sides)
def concave(e):
    c = e.Center()
    if abs(c.z - Z_TOP) < 0.01 and abs(abs(c.x) - X_IN) < 0.01:
        return True
    if abs(c.z - Z_TOP) < 0.01 and abs(c.y - Y_IN) < 0.01:
        return True
    if abs(abs(c.x) - X_IN) < 0.01 and abs(c.y - Y_IN) < 0.01:
        return True
    return False

part = part.edges().filter(concave).fillet(FR)
result = part

# 3) outer rim of the top face
#part = part.edges().filter(
#    lambda e: abs(e.Center().z - H) < 0.01 and (abs(e.Center().x) > 120.0 or abs(e.Center().y) > 80.0)
#).fillet(FR)

result = part