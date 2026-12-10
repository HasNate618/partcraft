import cadquery as cq

# ---------- parameters (mm) -------------------------------------------
L, H, W = 32.0, 12.0, 75.0     # along bag, jaw stack, across bag (print height)
rf = 1.5                       # front lip round
x0, w0, w1 = 5.3, 1.3, 3.2     # throat x, slot half width throat / mouth
ym = H / 2.0

def w_at(x):
    return w0 + (w1 - w0) * (x - x0) / (L - x0)

# ---------- outer body: two jaws + round spring back -------------------
outer = (
    cq.Workplane("XY")
    .box(L - 6.0, H, W, centered=False)
    .translate((6.0, 0.0, 0.0))
)
outer = outer.union(
    cq.Workplane("XY").center(6.0, ym).circle(6.0).extrude(W)
)

# ---------- tapered wedge slot (funnel mouth -> tight throat) ---------
slot = (
    cq.Workplane("XY")
    .polyline([(x0, ym + w0), (L, ym + w1), (L, ym - w1), (x0, ym - w0)])
    .close()
    .extrude(W + 4.0)
    .translate((0.0, 0.0, -2.0))
)
slot = slot.union(
    cq.Workplane("XY").center(x0, ym).circle(w0).extrude(W + 4.0).translate((0.0, 0.0, -2.0))
)

body = outer.cut(slot)

# ---------- grip ribs inside the jaws, alternating sides --------------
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

# ---------- soften the outer mouth corners ----------------------------
lips = [
    e for e in body.edges("|Z").vals()
    if e.Center().x > L - 0.4 and (e.Center().y < 0.4 or e.Center().y > H - 0.4)
]
body = body.newObject(lips).fillet(rf)

result = body