import cadquery as cq

L, W, H = 100.0, 60.0, 20.0   # outer envelope
wall = 2.0
floor_t = 3.0
R = 6.0                        # outer vertical corner radius
div_t = 5.0                    # divider thickness (X)
div_rib = 1.0                  # cosmetic fillet on divider top

# ---- outer body: rounded 100 x 60 x 20 box, base on Z=0 -------------------
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z").fillet(R)
)

# ---- inner cavity: 2 mm walls, 3 mm floor, 4 mm inside corner radius ------
cavity = (
    cq.Workplane("XY")
    .box(L - 2 * wall, W - 2 * wall, H - floor_t + 1.0, centered=(True, True, False))
    .translate((0, 0, floor_t))
    .edges("|Z").fillet(R - wall)
)

dish = outer.cut(cavity)

# ---- 5 mm divider across the middle, floor to rim -------------------------
divider = (
    cq.Workplane("XY")
    .box(div_t, W - 2 * wall + 1.0, H - floor_t, centered=(True, True, False))  # +1 overlap into walls
    .translate((0, 0, floor_t))
    .edges("|Y and >Z").fillet(div_rib)
)

result = dish.union(divider)

# ---- sanity: one well's volume check (X of long well = 45.5) --------------
well_len = (L - 2 * wall - div_t) / 2.0
well_w = W - 2 * wall
well_depth = H - floor_t
print("well length %.1f mm, width %.1f mm, depth %.1f mm" % (well_len, well_w, well_depth))