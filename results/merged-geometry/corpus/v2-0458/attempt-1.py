import math
import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 260.0     # overall width
H        = 200.0     # overall height
T_PANEL  = 5.0       # back panel thickness
LEAN     = 20.0      # lean-back angle from vertical (deg)
LEDGE    = 40.0      # base ledge depth in front of the panel
T_BASE   = 10.0      # base plate thickness
BACK_EXT = 5.0       # base material behind the panel foot
CLIP_H   = 15.0      # clip height above the base top
CLIP_T   = 8.0       # clip thickness
CLIP_W   = 30.0      # clip width (X)
CLIP_XC  = 100.0     # clip centre offset from centreline
R_BIG    = 4.0       # main fillet radius
R_SMALL  = 2.0       # fillet radius on the thin panel edges

tr    = math.radians(LEAN)
slope = math.tan(tr)
cosl  = math.cos(tr)
sinl  = math.sin(tr)

# ---------------- base ----------------
base_d = LEDGE + BACK_EXT                     # 45
base = (cq.Workplane("XY")
        .box(W, base_d, T_BASE)
        .translate((0.0, -(base_d / 2.0 - BACK_EXT), T_BASE / 2.0)))

# ---------------- back panel (profile extruded across X) ----------------
yf0 = -T_BASE * slope                 # front face at z=0
yb0 = yf0 + T_PANEL / cosl            # back face at z=0
yft = (H - T_BASE) * slope            # front face at z=H
zbt = H - T_PANEL * sinl              # back face at the top cap
ybt = yft + T_PANEL * cosl
panel = (cq.Workplane("YZ")
         .polyline([(yf0, 0.0), (yb0, 0.0), (ybt, zbt), (yft, H)])
         .close()
         .extrude(W)
         .translate((-W / 2.0, 0.0, 0.0)))

body = base.union(panel)

# ---------------- fillets ----------------
def fillet_box(shape, mn, mx, r):
    return shape.edges(cq.selectors.BoxSelector(mn, mx)).fillet(r)

# 4 mm: concave book-corner + base front top edge + base top side edges
body = fillet_box(body, (-W / 2 - 1, -LEDGE - 0.5, T_BASE - 0.5),
                        ( W / 2 + 1,        0.5, T_BASE + 0.5), R_BIG)
# 4 mm: base front vertical corner edges
body = fillet_box(body, (-W / 2 - 1, -LEDGE - 0.5, 0.5),
                        ( W / 2 + 1, -LEDGE + 0.5, T_BASE - 0.5), R_BIG)
# 4 mm: base rear vertical corner edges + base rear / panel back junction
body = fillet_box(body, (-W / 2 - 1, BACK_EXT - 0.5, 0.5),
                        ( W / 2 + 1, BACK_EXT + 0.5, 9.6), R_BIG)
# 2 mm: panel top cap edges (4 edges of the 5 mm thick cap)
body = fillet_box(body, (-W / 2 - 1, 60.0, 197.0),
                        ( W / 2 + 1, 80.0, 201.0), R_SMALL)
# 2 mm: panel sloped side edges (limited by the 5 mm panel thickness)
body = fillet_box(body, ( W / 2 - 1, -1.0, T_BASE + 0.5),
                        ( W / 2 + 1, 75.0, 190.0), R_SMALL)
body = fillet_box(body, (-W / 2 - 1, -1.0, T_BASE + 0.5),
                        (-W / 2 + 1, 75.0, 190.0), R_SMALL)

# ---------------- page clips (rigid curved tabs) ----------------
R_IN  = 30.0
R_OUT = R_IN + CLIP_T                  # 38
zc    = T_BASE                         # arc centre height
cy    = -2.5 + R_IN                    # 27.5  -> 2.5 mm page slot at the bottom
th_bot = math.radians(-10.0)           # sink 5 mm into the base plate
th_top = math.asin(CLIP_H / R_IN)      # 30 deg -> 15 mm above base top
th_otp = math.asin(CLIP_H / R_OUT)

def ip(th): return (cy - R_IN * math.cos(th),  zc + R_IN * math.sin(th))
def op(th): return (cy - R_OUT * math.cos(th), zc + R_OUT * math.sin(th))

a0, a1, a2 = ip(th_bot), ip((th_bot + th_top) / 2.0), ip(th_top)
b0, b1, b2 = op(th_otp), op((th_bot + th_otp) / 2.0), op(th_bot)

def make_clip(xc):
    return (cq.Workplane("YZ")
            .moveTo(*a0)
            .threePointArc(a1, a2)
            .lineTo(*b0)
            .threePointArc(b1, b2)
            .close()
            .extrude(CLIP_W)
            .translate((xc - CLIP_W / 2.0, 0.0, 0.0)))

body = body.union(make_clip(CLIP_XC)).union(make_clip(-CLIP_XC))
result = body