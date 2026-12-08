import cadquery as cq
import math

# ---- Chunky knurled thumb screw for a small clamp (all mm) ----
# Head: 26 mm dia x 10 mm thick, scalloped straight knurl for grip
# Shank: 8 mm dia x 20 mm long with coarse 2 mm pitch printed thread
head_d = 26.0
head_h = 10.0
knurl_n = 24
knurl_r = 1.4
shank_d = 8.0
shank_len = 20.0
thread_pitch = 2.0
thread_depth = 1.0

# Head disc with chamfered rims
head = cq.Workplane("XY").circle(head_d / 2).extrude(head_h)
head = head.edges("%CIRCLE").chamfer(1.0)

# Straight knurl: cut vertical scallop cylinders around the rim
knurl = cq.Workplane("XY")
for i in range(knurl_n):
    a = 2 * math.pi * i / knurl_n
    x = (head_d / 2) * math.cos(a)
    y = (head_d / 2) * math.sin(a)
    knurl = knurl.union(
        cq.Workplane("XY").moveTo(x, y).circle(knurl_r).extrude(head_h)
    )
head = head.cut(knurl)

# Shank core (minor radius) extending downward from head underside
core_r = shank_d / 2 - thread_depth
shank = cq.Workplane("XY").circle(core_r).extrude(-shank_len)

# Coarse helical thread swept along a helix, trapezoidal print-friendly profile
helix = cq.Wire.makeHelix(thread_pitch, shank_len - 2.0, core_r)
helix = helix.translate((0, 0, -shank_len + 1.0))
prof = (
    cq.Workplane("XZ", origin=(core_r, 0, -shank_len + 1.0))
    .polyline([(-0.3, -0.85), (thread_depth, -0.25), (thread_depth, 0.25), (-0.3, 0.85)])
    .close()
)
thread = prof.sweep(cq.Workplane(obj=helix), isFrenet=True)

# Lead-in chamfer at the free end of the shank (revolved cutting ring)
outer = core_r + thread_depth + 1.0
tip_cut = (
    cq.Workplane("XZ")
    .polyline([(outer, -shank_len), (outer, -shank_len + 1.5), (core_r - 0.8, -shank_len)])
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

result = head.union(shank).union(thread).cut(tip_cut)