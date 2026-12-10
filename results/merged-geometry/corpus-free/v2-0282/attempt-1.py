import cadquery as cq

L, W, H = 150.0, 100.0, 20.0
t = 1.5
R_out = 4.0
R_in = R_out - t          # 2.5

# ---- outer shell -------------------------------------------------
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z").fillet(R_out)
)

cavity = (
    cq.Workplane("XY")
    .workplane(offset=t)
    .rect(L - 2 * t, W - 2 * t)
    .extrude(H - t)
    .edges("|Z").fillet(R_in)
)

tray = outer.cut(cavity)

# ---- partitions (1.5 mm cross, full interior height) -------------
p = 1.5
ov = 1.0                       # embed ends into walls so union is solid
hx = (L - 2 * t) / 2           # 73.5
hy = (W - 2 * t) / 2           # 48.5

part_x = (
    cq.Workplane("XY")
    .box(2 * (hx + ov), p, H - t, centered=False)
    .translate((-(hx + ov), -p / 2, t))
)
part_y = (
    cq.Workplane("XY")
    .box(p, 2 * (hy + ov), H - t, centered=False)
    .translate((-p / 2, -(hy + ov), t))
)

tray = tray.union(part_x).union(part_y)

# ---- finger notch in front wall (10 mm wide, 8 mm deep) ----------
cw = (hx - p / 2) / 2          # 36.375  half compartment width
x0 = -(p / 2 + cw)             # -37.125 centre of front-left compartment

nw = 10.0
nd = 8.0
r = nw / 2.0
nz = H - nd                    # 12.0

rect = (
    cq.Workplane("XY")
    .box(nw, 7.0, (H - (nz + r)) + 1.0, centered=False)
    .translate((x0 - r, -53.0, nz + r))
)
cyl = (
    cq.Workplane("XZ")
    .center(x0, nz + r)
    .circle(r)
    .extrude(3.5, both=True)
    .translate((0, -49.5, 0))
)

result = tray.cut(rect).cut(cyl)