import cadquery as cq
import math

# ---------------- star head profile (6 lobes, tips R25, valleys R14) ----------
def star_radius(t):
    g = (0.5 + 0.5*math.cos(6.0*t))**1.25   # 1 at tips, 0 at valleys, flat valley bottom
    return 14.0 + 11.0*g

N = 120
pts = []
for i in range(N):
    t = 2.0*math.pi*i/N
    r = star_radius(t)
    pts.append((r*math.cos(t), r*math.sin(t)))

HEAD_T = 8.0      # star head thickness
BOSS_H = 16.0     # boss height
BOSS_R = 9.0      # boss radius (5 mm wall at thread crest)
H = HEAD_T + BOSS_H

# star head sits on the bed (print flat), boss on top
knob = cq.Workplane("XY").spline(pts, periodic=True, makeWire=True).extrude(HEAD_T)
knob = knob.union(cq.Workplane("XY").workplane(offset=HEAD_T).circle(BOSS_R).extrude(BOSS_H))

# 1.5 mm edge fillets: star top rim + boss root, and boss top rim
knob = knob.edges(cq.selectors.BoxSelector((-26, -26, HEAD_T - 0.05), (26, 26, HEAD_T + 0.05))).fillet(1.5)
knob = knob.edges(cq.selectors.BoxSelector((-26, -26, H - 0.05), (26, 26, H + 0.05))).fillet(1.5)

# ---------------- M8 x 1.25 internal thread ----------------------------------
pitch = 1.25
r_min = 3.4      # 6.8 mm minor dia
r_maj = 4.0      # 8.0 mm major dia
th = H + 2.0

helix = cq.Wire.makeHelix(pitch=pitch, height=th, radius=r_min)
prof = (cq.Workplane("XZ").center(r_min, 0.0)
        .polyline([(-0.35, -0.55), (-0.35, 0.55), (r_maj - r_min + 0.03, 0.0)])
        .close())
ridge = prof.sweep(cq.Workplane(obj=helix), isFrenet=True)
bolt = cq.Workplane("XY").circle(r_min).extrude(th).union(ridge)
bolt = bolt.translate((0, 0, -1.0))     # lead-in below the bed face

knob = knob.cut(bolt)

# thread lead-in countersinks at both mouths
cs_top = cq.Solid.makeCone(4.6, 3.85, 0.7, pnt=(0, 0, H), dir=(0, 0, -1))
cs_bot = cq.Solid.makeCone(4.6, 3.85, 0.7, pnt=(0, 0, 0), dir=(0, 0, 1))
knob = knob.cut(cq.Workplane(obj=cs_top)).cut(cq.Workplane(obj=cs_bot))

result = knob