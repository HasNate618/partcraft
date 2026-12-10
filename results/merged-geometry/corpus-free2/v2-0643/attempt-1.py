import cadquery as cq
import math

# ---------------- parameters ----------------
W        = 250.0          # overall width
D        = 180.0          # overall depth (base footprint, front-to-back)
H_BACK   = 200.0          # height of back
H_FRONT  = 110.0          # height of front lip
BASE_T   = 4.0            # base plate thickness
LEAN     = 3.0            # slight backward lean (deg)
SLOT_W   = 35.0           # slot clear width
DIV_T    = 3.0            # divider thickness
LIP_T    = 3.0            # front lip thickness

T   = math.tan(math.radians(LEAN))
RUN = (H_BACK - BASE_T) * T                 # horizontal run of the lean
BODY_D  = D - RUN                           # body depth at the base
YLB     = LIP_T / math.cos(math.radians(LEAN))   # y of lip back face at base
SIDE_W  = (W - 4*SLOT_W - 3*DIV_T) / 2.0    # end panels take up the slack
ZS      = BASE_T - 1.0                      # walls dip 1 mm into base (robust fuse)

# ---------------- base plate ----------------
base = (cq.Workplane("XY")
        .box(W, D, BASE_T)
        .translate((0, D/2.0, BASE_T/2.0)))

# ---------------- front lip (full width, 110 mm tall, leaning 3 deg) ----------------
lip_pts = [(0.0, ZS),
           (YLB, ZS),
           (YLB + (H_FRONT - ZS)*T, H_FRONT),
           ((H_FRONT - ZS)*T, H_FRONT)]
lip = (cq.Workplane("YZ", origin=(-W/2.0, 0, 0))
       .polyline(lip_pts).close().extrude(W))

# ---------------- divider / end-wall plates ----------------
div_pts = [(YLB - 1.0, ZS),                              # front-bottom (1 mm into lip)
           (BODY_D, ZS),                                 # back-bottom
           (D, H_BACK),                                  # back-top
           (YLB - 1.0 + (H_FRONT - ZS)*T, H_FRONT)]      # front-top where lip ends

xs = []
x = -W/2.0
xs.append((x, x + SIDE_W)); x += SIDE_W
for k in range(3):
    x += SLOT_W
    xs.append((x, x + DIV_T)); x += DIV_T
x += SLOT_W
xs.append((x, x + SIDE_W))

result = base
for (x0, x1) in xs:
    p = (cq.Workplane("YZ", origin=(x0, 0, 0))
         .polyline(div_pts).close().extrude(x1 - x0))
    result = result.union(p)
result = result.union(lip).clean()

# ---------------- finishing: soften outer edges ----------------
try:
    outer = result.faces(cq.selectors.BoxSelector(
        (-W/2.0 - 0.1, -1, -1), (-W/2.0 + 0.1, D + 1, H_BACK + 1), True))
    result = result.edges(cq.selectors.BoxSelector(
        (-W/2.0 - 0.1, -1, -1), (-W/2.0 + 0.1, D + 1, H_BACK + 1), True))
    print("outer edges found:", len(result.vals()))
except Exception as e:
    print("selector issue:", e)