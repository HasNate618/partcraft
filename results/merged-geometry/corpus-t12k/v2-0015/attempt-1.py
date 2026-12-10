import cadquery as cq

W = 40.0          # width  (X)
H = 60.0          # height (Z)
D = 30.0          # jaw depth (Y, table side)
FRONT = 20.0      # front block thickness (Y = -20 .. 0)
GAP_BACK = 24.4   # jaw opening at the spine (slight interference -> friction grip)
GAP_MOUTH = 25.6  # jaw opening at the mouth (lead-in wedge)

zb_back  = (H - GAP_BACK) / 2.0    # 17.8
zb_mouth = (H - GAP_MOUTH) / 2.0   # 17.2
zt_back  = H - zb_back             # 42.2
zt_mouth = H - zt_mouth_dummy if False else H - zb_mouth   # 42.8

# ---------- C-clamp body : profile in YZ, extruded across the 40 mm width ----------
pts = [
    (-FRONT, 0.0),
    (0.0, 0.0),
    (D, 0.0),
    (D, zb_mouth),
    (0.0, zb_back),
    (0.0, zt_back),
    (D, zt_mouth),
    (D, H),
    (0.0, H),
    (-FRONT, H),
]

body = cq.Workplane("YZ").polyline(pts).close().extrude(W)

# ---------- vertical 12 mm cable channel in the front face ----------
# bore R6, axis Z at (x=20, y=-10)  -> 4 mm wall behind it
bore = cq.Workplane("XY").center(20, -10).circle(6.0).extrude(H)
# snap slot 8 mm wide, from front face into the bore
slot = cq.Workplane("XY").center(20, -15.5).rect(8.0, 13.0).extrude(H)
body = body.cut(bore.union(slot))

# ---------- 4 mm walls : hollow out both jaws (open at the back) ----------
cav_b = cq.Workplane("XY").box(32, 21, 9.4).translate((20, 20.5, 8.7))
cav_t = cq.Workplane("XY").box(32, 21, 9.4).translate((20, 20.5, 51.3))
body = body.cut(cav_b).cut(cav_t)

result = body.clean()