import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W = 300.0      # overall width  (X)
D = 120.0      # base depth     (Y)
H = 220.0      # overall height (Z)
T = 4.0        # wall / plate thickness
ANG = 70.0     # back plate tilt measured from the horizontal

CW = 15.0      # page clip width  (X)
CH = 15.0      # page clip height above the base top
CD = 9.0       # page clip lip depth (Y)
CT = 4.0       # page clip lip thickness
R_CORNER = 12.0

a = math.radians(ANG)
s, c, tn = math.sin(a), math.cos(a), math.tan(a)

# ---- back plate: outer (rear) face through top rear corner (D,H) at 70 deg ----
yr = D - (H - T) / tn            # rear face y where it meets the base top
y0 = yr - T * s                  # reference point on the front face
z0 = T + T * c
yf_T = y0 - (z0 - T) / tn        # front face y at base top level
yf_H = y0 + (H - z0) * c / s     # front face y at the top

outline = [
    (0.0, 0.0),      # front bottom
    (D, 0.0),        # rear bottom
    (D, T),          # rear edge of the base
    (yr, T),         # foot of the leaning back plate
    (D, H),          # top rear corner
    (yf_H, H),       # top front corner
    (yf_T, T),       # back plate meets base top
    (0.0, T),        # front top of base
]

body = cq.Workplane("YZ").polyline(outline).close().extrude(W)

# soften the two front corners of the base
front_edges = body.edges("|Z").filter(lambda e: abs(e.Center().y) < 0.5)
body = front_edges.fillet(R_CORNER)

# ---- two 15 mm page clips at the bottom front --------------------------------
clip_h = T + CH                  # top of the post (above the bed)
lip_z = clip_h - CT              # underside of the hook lip
clip_prof = [
    (0.0, 0.0),
    (0.0, clip_h),
    (T + CD, clip_h),
    (T + CD, lip_z),
    (T, lip_z),
    (T, 0.0),
]
clip = cq.Workplane("YZ").polyline(clip_prof).close().extrude(CW)

x_out = W / 2.0 - 10.0           # outer edge of each clip
c1 = clip.translate((x_out - CW, 0, 0))
c2 = clip.translate((W - x_out, 0, 0))

result = body.union(c1).union(c2)