import cadquery as cq

# ---------------- dimensions (mm) ----------------
BASE_W, BASE_D, BASE_T = 120.0, 90.0, 8.0      # base plate 120 x 90 x 8
PANEL_W, PANEL_T, H = 130.0, 5.0, 110.0        # back wall 130 wide, 5 mm wall, 110 tall
LIP_D, LIP_H, LIP_OVER = 10.0, 18.0, 5.0       # front lip: top 10 mm above base top
R_IN, R_OUT = 30.0, 45.0                       # cradle bore 60 dia, 15 mm thick walls
ZC, Z_RIM = 52.0, 75.0                         # cradle axis height / rim height
U_Y0, U_Y1 = -30.0, 47.0                       # cradle extent along Y
NOTCH_W, NOTCH_END = 25.0, -25.0               # 25 mm wide cable wrap notch

# ---- 1. base plate -------------------------------------------------
base = cq.Workplane("XY").rect(BASE_W, BASE_D).extrude(BASE_T)
base = base.edges("|Z").fillet(12.0)

# ---- 2. front lip (5 mm past base front, 10 mm above base top) ------
lip = (
    cq.Workplane("XY")
    .center(0, -(BASE_D / 2 + LIP_OVER) + LIP_D / 2 - 1.0)
    .rect(BASE_W, LIP_D)
    .extrude(LIP_H)
)
lip = lip.edges(">Z").fillet(3.0)

# ---- 3. back wall 130 x 110 x 5, rounded top corners ----------------
panel = cq.Workplane("XY").center(0, H / 2).rect(PANEL_W, H).extrude(PANEL_T)
for sx in (-1.0, 1.0):
    panel = panel.cut(
        cq.Workplane("XY")
        .center(sx * (PANEL_W / 2 - 15.0), H - 15.0)
        .circle(15.0)
        .extrude(PANEL_T)
    )
panel = panel.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, BASE_D / 2 + PANEL_T, 0))

# ---- 4. U-shaped cradle: 60 mm bore, 15 mm walls, open top ----------
L = U_Y1 - U_Y0
outer = cq.Workplane("XY").moveTo(0, ZC).circle(R_OUT).extrude(L)
outer = outer.union(
    cq.Workplane("XY").moveTo(0, (ZC + Z_RIM) / 2).rect(2 * R_OUT, Z_RIM - ZC).extrude(L)
)
cap_cut = (
    cq.Workplane("XY")
    .center(0, Z_RIM + 25.0)
    .rect(4 * R_OUT, 50.0)
    .extrude(L + 10.0)
    .translate((0, 0, -5.0))
)
outer = outer.cut(cap_cut)                      # trim flush to the rim
inner = cq.Workplane("XY").moveTo(0, ZC).circle(R_IN).extrude(L)
inner = inner.union(
    cq.Workplane("XY").moveTo(0, (ZC + Z_RIM) / 2).rect(2 * R_IN, Z_RIM - ZC).extrude(L)
)
cradle = outer.cut(inner)
cradle = cradle.edges(">Y").fillet(3.0)
cradle = cradle.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, U_Y1, 0))

# ---- 5. cable wrap notch: 25 mm slot through base + front lip -------
cut_box = (
    cq.Workplane("XY")
    .center(0, -40.0)
    .rect(NOTCH_W, 30.0)
    .extrude(20.0)
    .translate((0, 0, -1.0))
)
cut_cyl = (
    cq.Workplane("XY")
    .moveTo(0, NOTCH_END)
    .circle(NOTCH_W / 2)
    .extrude(20.0)
    .translate((0, 0, -1.0))
)
cutter = cut_box.union(cut_cyl)

# ---- assemble -------------------------------------------------------
dock = base.union(lip).union(panel).union(cradle).cut(cutter)
result = dock