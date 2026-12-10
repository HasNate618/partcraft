import cadquery as cq

# ---------------- parameters (mm) ----------------
BASE_X = 150.0
BASE_Y = 44.0
BASE_T = 5.0
COMB_L = 120.0
H_TOP = 19.0
GROOVE_BOT = 4.0
Z_WALL = 16.0
RIB = 2.0
LIP_F = 0.78

cables = [1.5, 2.0, 2.5, 3.0, 4.0]   # groove radii -> cable dia 3,4,5,6,8

# ---------------- base plate ----------------
body = (
    cq.Workplane("XY")
    .rect(BASE_X, BASE_Y)
    .extrude(BASE_T)
    .edges("|Z")
    .fillet(6.0)
)

# ---------------- comb block ----------------
comb = (
    cq.Workplane("XY")
    .workplane(offset=BASE_T)
    .rect(COMB_L, BASE_Y)
    .extrude(H_TOP - BASE_T)
)
body = body.union(comb)

# ---------------- groove cutters ----------------
cursor = -BASE_Y / 2.0 + (BASE_Y - (sum(2 * r for r in cables) + RIB * (len(cables) - 1))) / 2.0
for r in cables:
    yc = cursor + r
    cursor += 2 * r + RIB
    zc = GROOVE_BOT + r
    w = LIP_F * r
    cut = (
        cq.Workplane("YZ")
        .moveTo(-w, H_TOP + 5)
        .lineTo(-w, H_TOP)
        .lineTo(-r, Z_WALL)
        .lineTo(-r, zc)
        .threePointArc((0, zc - r), (r, zc))
        .lineTo(r, Z_WALL)
        .lineTo(w, H_TOP)
        .lineTo(w, H_TOP + 5)
        .close()
        .extrude(COMB_L + 6)
        .translate((-COMB_L / 2.0 - 3, yc, 0))
    )
    body = body.cut(cut)

# ---------------- mounting holes (countersunk) ----------------
for x in (-67.5, 67.5):
    # 90 deg countersink for an M4 flat-head screw, plus the shank hole
    csk = cq.Solid.makeCone(
        4.5, 2.5, 2.0, cq.Vector(x, 0, BASE_T - 2.0), cq.Vector(0, 0, 1)
    )
    shank = cq.Workplane("XY").center(x, 0).circle(2.5).extrude(BASE_T + 1)
    body = body.cut(csk).cut(shank)

result = body