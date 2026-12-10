import cadquery as cq
import math

# ---------------- parameters ----------------
W = 300.0      # overall width (X)
D = 120.0      # base depth (Y)
H = 220.0      # overall height (Z)
T = 4.0        # wall / plate thickness
ANG = 70.0     # back plate tilt from horizontal (leaning back)

CW = 15.0      # page clip width
CH = 15.0      # page clip height above base
CD = 9.0       # page clip lip depth
CT = 4.0       # page clip lip thickness

a = math.radians(ANG)
s, c, tn = math.sin(a), math.cos(a), math.tan(a)

# ---- back plate geometry (profile drawn in the YZ plane) --------------------
# rear face of the plate passes through the top rear corner (D, H) at 70 deg
yr = D - (H - T) / tn            # rear face y at base top level
y0 = yr - T * s                  # a point on the front face
z0 = T + T * c
yf_T = y0 - (z0 - T) / tn        # front face y at z = T (base top)
yf_H = y0 + (H - z0) * c / s     # front face y at z = H (top)

outline = [
    (0.0, 0.0),      # front bottom
    (D, 0.0),        # rear bottom
    (D, T),          # rear edge of base
    (yr, T),         # foot of the leaning back plate
    (D, H),          # top rear
    (yf_H, H),       # top front
    (yf_T, T),       # back plate meets base top
    (0.0, T),        # front top of base
]

body = cq.Workplane("YZ").polyline(outline).close().extrude(W)

# ---- two page clips at the bottom front ------------------------------------
clip_h = T + CH                  # top of post above bed
lip_z = clip_h - CT              # underside of the lip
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