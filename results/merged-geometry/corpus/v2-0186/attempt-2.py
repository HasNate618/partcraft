import cadquery as cq
import math

L = 90.0        # length along X
W = 50.0        # width along Y
B = 6.0         # base thickness
H = 40.0        # total height of the cushion
T = 4.0         # wall thickness
R = 5.0         # edge radius
FRONT_H = 16.0  # height of the front face of the cushion
ANG = 30.0      # ramp angle

run = (H - FRONT_H) / math.tan(math.radians(ANG))   # 41.57
xc = -L / 2 + run                                   # crest x = -3.43

# ---- outer wedge (base slab + inclined cushion), one extrusion ----
profile = [(-L / 2, 0), (L / 2, 0), (L / 2, H), (xc, H), (-L / 2, FRONT_H)]
outer = cq.Workplane("XZ").polyline(profile).close().extrude(W / 2, both=True)
outer = outer.edges().fillet(R)

# ---- hollow interior: 4 mm walls, open at the front bottom ----
inner_front_z = FRONT_H - T / math.cos(math.radians(ANG))          # 11.38
x_inner_top = -L / 2 + (H - T - inner_front_z) / math.tan(math.radians(ANG))
cav_pts = [(-L / 2, B), (-L / 2, inner_front_z), (x_inner_top, H - T),
           (L / 2 - T, H - T), (L / 2 - T, B)]
cav = cq.Workplane("XZ").polyline(cav_pts).close().extrude((W - 2 * T) / 2, both=True)

# ---- 25 wide x 15 deep strap channel across the top, centred on the crest ----
chan = cq.Workplane("XY").box(25, W + 20, 20).translate((xc, 0, H - 10))

result = outer.cut(cav).cut(chan)

# soften the two strap-channel rim edges (wall is only 4 mm, so 1.5 mm round)
sel_front = cq.selectors.BoxSelector((-17.5, -30, 31), (-15.0, 30, 45))
sel_back = cq.selectors.BoxSelector((8.4, -30, 38), (10.2, 30, 45))
result = result.edges(sel_front).fillet(1.5)
result = result.edges(sel_back).fillet(1.5)