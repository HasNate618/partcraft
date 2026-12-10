import cadquery as cq

# ---- Parameters (mm) -------------------------------------------------
L = 32.0     # depth along the bag (X)
H = 12.0     # jaw + slot + jaw (Y)
W = 75.0     # width across the bag (Z) -> print height
rf = 2.0     # front lip round
x0 = 5.3     # slot throat (start of taper)
w0 = 1.3     # slot half-width at throat  -> 2.6 mm gap
w1 = 3.2     # slot half-width at mouth   -> 6.4 mm gap
ym = H / 2.0
c = 0.7071067811865476

def w_at(x):
    return w0 + (w1 - w0) * (x - x0) / (L - x0)

# ---- Outer profile: rounded back spring + tapered jaws ----------------
outer = (
    cq.Workplane("XY")
    .moveTo(6.0, 0.0)
    .lineTo(L - rf, 0.0)
    .threePointArc((L - rf + rf * c, rf - rf * c), (L, rf))
    .lineTo(L, H - rf)
    .threePointArc((L - rf + rf * c, H - rf + rf * c), (L - rf, H))
    .lineTo(6.0, H)
    .threePointArc((0.0, ym), (6.0, 0.0))
    .extrude(W)
)

# ---- Wedge slot: wide funnel at the mouth, tight throat at the back ---
slot = (
    cq.Workplane("XY")
    .moveTo(x0, ym + w0)
    .lineTo(L, ym + w1)
    .lineTo(L, ym - w1)
    .lineTo(x0, ym - w0)
    .threePointArc((x0 - w0, ym), (x0, ym + w0))
    .extrude(W + 4.0)
    .translate((0, 0, -2.0))
)

body = outer.cut(slot)

# ---- Grip ribs inside the jaws (alternating sides), vertical ridges ---
for xr, side in [(14.0, -1), (18.0, 1), (22.0, -1), (26.0, 1), (30.0, -1)]:
    xa, xb = xr - 0.5, xr + 0.5
    if side < 0:
        ylo = ym - w_at(xb) - 1.2
        yhi = ym - w_at(xr) + 0.45
    else:
        ylo = ym + w_at(xr) - 0.45
        yhi = ym + w_at(xb) + 1.2
    rib = (
        cq.Workplane("XY")
        .box(xb - xa, yhi - ylo, W - 16.0)
        .translate(((xa + xb) / 2.0, (ylo + yhi) / 2.0, W / 2.0))
    )
    body = body.union(rib)

result = body