import cadquery as cq

# ---- parameters ----
L, W, H = 150.0, 90.0, 55.0     # outer footprint and height
t = 2.5                          # wall thickness
floor = 3.0                      # floor thickness
r = 6.0                          # outer vertical corner radius
n_ch = 4                         # number of cable channels
div_t = 2.0                      # divider thickness
div_h = 48.0                     # divider height above floor
slot_w = 9.0                     # cable egress slot width
slot_h = 14.0                    # cable egress slot depth from top rim

# ---- outer shell ----
body = cq.Workplane("XY").rect(L, W).extrude(H)
body = body.edges("|Z").fillet(r)

cav = (
    cq.Workplane("XY")
    .workplane(offset=floor)
    .rect(L - 2 * t, W - 2 * t)
    .extrude(H)
)
cav = cav.edges("|Z").fillet(r - t)
body = body.cut(cav)

# ---- dividers ----
Xi = L - 2 * t                                   # inner length
chw = (Xi - (n_ch - 1) * div_t) / n_ch           # channel width

for i in range(1, n_ch):
    x = -Xi / 2 + i * (chw + div_t) - div_t / 2
    d = (
        cq.Workplane("XY")
        .workplane(offset=floor - 1.0)
        .center(x, 0)
        .rect(div_t, W - 2 * t + 2.0)            # overlaps 1 mm into each side wall
        .extrude(div_h + 1.0)
    )
    body = body.union(d)

# ---- cable egress slots in the front wall (-Y side) ----
for i in range(n_ch):
    x = -Xi / 2 + chw / 2 + i * (chw + div_t)
    s = (
        cq.Workplane("XY")
        .workplane(offset=H - slot_h)
        .center(x, -W / 2 + t / 2)
        .rect(slot_w, t + 2.0)                   # through wall, with clearance
        .extrude(slot_h + 1.0)
    )
    body = body.cut(s)

result = body

# ---- report ----
bb = result.val().BoundingBox()
print("bbox: %.1f x %.1f x %.1f" % (bb.xlen, bb.ylen, bb.zlen))
print("volume: %.0f mm^3" % result.val().Volume())
print("solids: %d" % len(result.solids().vals()))
print("channel width: %.2f mm" % chw)