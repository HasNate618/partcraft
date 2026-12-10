import cadquery as cq

# ---------------- parameters (mm) ----------------
r_aa   = 7.7     # AA radius 7.25 + clearance
r_aaa  = 5.5     # AAA radius 5.25 + clearance
groove_len = 54.0    # trough length (AA is 50.5 long)
end_wall   = 6.0     # end walls so cells cannot roll out
side_margin = 4.0    # material outside the outermost trough
pitch  = 17.0        # centre-to-centre row spacing (prints handles this ridge)
tray_h = 16.0        # tray height; trough axis sits at the rim
corner_r = 5.0
n_aa, n_aaa = 4, 4
n = n_aa + n_aaa

width = side_margin + r_aa + (n - 1) * pitch + r_aa + side_margin   # X
depth = 2 * end_wall + groove_len                                   # Y

# ---------------- tray body ----------------
tray = (
    cq.Workplane("XY")
    .box(width, depth, tray_h, centered=(True, True, False))
    .edges("|Z")
    .fillet(corner_r)
)

# ---------------- trough cuts ----------------
y0 = -depth / 2 + end_wall
cutters = []
for i in range(n):
    x = -width / 2 + side_margin + r_aa + i * pitch
    if i < n_aa:
        rad = r_aa          # AA rows at the -X end
    else:
        rad = r_aaa         # AAA rows at the +X end
    cutters.append(
        cq.Solid.makeCylinder(
            rad, groove_len,
            cq.Vector(x, y0, tray_h),      # axis on the top face -> half-round groove
            cq.Vector(0, 1, 0),
        )
    )

tray = tray.cut(cq.Compound.makeCompound(cutters))

# ---------------- grab notches at one trough end ----------------
# shallow scallop in each end wall so a cell can be tipped out with a finger
notches = []
for i in range(n):
    x = -width / 2 + side_margin + r_aa + i * pitch
    rad = r_aa if i < n_aa else r_aaa
    notches.append(
        cq.Solid.makeCylinder(
            rad * 0.55, end_wall + 6.0,
            cq.Vector(x, depth / 2 + 5.0, tray_h + 0.0),  # along Y from +Y wall inward
            cq.Vector(0, -1, 0),
        )
    )
tray = tray.cut(cq.Compound.makeCompound(notches))

result = tray