import cadquery as cq

# ---------------- parameters ----------------
W      = 220.0   # overall width  (X)
D      = 120.0   # overall depth  (Y)
H      = 55.0    # overall height (Z)
t      = 2.5     # base / back wall / minimum wall thickness
slot_w = 40.0    # slot width
div_t  = 2.0     # divider thickness
n      = 5       # number of slots

# leftover width goes into the two end walls
end_w = (W - (n * slot_w + (n - 1) * div_t)) / 2.0   # = 6.0 mm

# ---------------- outer block ----------------
tray = (
    cq.Workplane("XY")
    .box(W, D, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(3.0)
)

# ---------------- slot pockets ----------------
# open top, open front (+ Y = back wall, -Y = open front)
pocket_y0 = -D / 2.0 - 1.0          # protrude past the open front
pocket_y1 =  D / 2.0 - t            # stop at inner face of back wall
pocket_z0 =  t                      # floor top
pocket_z1 =  H + 1.0                # protrude past the open top

py_len = pocket_y1 - pocket_y0
py_mid = (pocket_y0 + pocket_y1) / 2.0
pz_len = pocket_z1 - pocket_z0
pz_mid = (pocket_z0 + pocket_z1) / 2.0

x0 = -W / 2.0 + end_w               # inner face of left end wall

for i in range(n):
    cx = x0 + i * (slot_w + div_t) + slot_w / 2.0
    cutter = (
        cq.Workplane("XY")
        .box(slot_w, py_len, pz_len)
        .translate((cx, py_mid, pz_mid))
    )
    tray = tray.cut(cutter)

# soften the sharp top edges of walls / dividers
tray = tray.edges(">Z").fillet(0.6)

result = tray