import cadquery as cq
import math

# ---- nominal dimensions (mm) ----
L       = 70.0   # overall length (spine outer face -> mouth)
W       = 18.0   # overall width
H       = 12.0   # overall height (folded)
T       = 2.5    # body / jaw wall thickness
GAP     = 4.0    # jaw gap at the mouth
HINGE   = 1.5    # living-hinge web thickness across the spine

R_OUT = H / 2.0            # 6.0  spine outer radius
CZ    = H / 2.0            # 6.0  spine centre height
CX    = R_OUT              # 6.0  spine centre x
R_IN  = R_OUT - T          # 3.5  spine inner radius

Z_MOUTH_LOW = T + GAP      # 6.5  underside of top jaw at the mouth
Z_MOUTH_TOP = T + GAP + T  # 9.0  top side of top jaw at the mouth

# ---- side profile (XZ plane) -------------------------------------------
# outer boundary, traversed anticlockwise: bottom jaw -> spine -> top jaw
prof = (
    cq.Workplane("XZ")
    .moveTo(CX, 0.0)                 # bottom tangent of spine outer arc
    .lineTo(L, 0.0)                  # underside of bottom jaw
    .lineTo(L, T)                    # mouth edge of bottom jaw
    .lineTo(CX, T)                   # top face of bottom jaw
    # inner (concave) surface of the spine, semicircle through (CX-R_IN, CZ)
    .threePointArc((CX - R_IN, CZ), (CX, T + 2.0 * R_IN))
    # underside of top jaw, converging to the 4 mm mouth gap
    .lineTo(L, Z_MOUTH_LOW)
    .lineTo(L, Z_MOUTH_TOP)          # mouth edge of top jaw
    .lineTo(CX, H)                   # top face of top jaw, back to spine
    # outer surface of the spine, semicircle through (0, CZ)
    .threePointArc((CX - R_OUT, CZ), (CX, 0.0))
    .close()
)

body = prof.extrude(W / 2.0, both=True)

# ---- ribbed grip pads on the inside faces ------------------------------
RIB_H     = 0.6      # rib height above the jaw face
RIB_EMBED = 0.25     # embedded into the jaw so the union is solid
RIB_W     = 1.2      # rib width along the clip
RIB_SPAN  = W - 2.0  # rib length across the clip (1 mm border each side)

def z_underside(x):
    """z of the top-jaw underside at station x (linear taper)."""
    return (T + 2.0 * R_IN) + (Z_MOUTH_LOW - (T + 2.0 * R_IN)) * (x - CX) / (L - CX)

ribs = None
# bottom jaw, ribs pointing up
for x in [34.0, 39.0, 44.0, 49.0, 54.0, 59.0, 64.0]:
    r = (cq.Workplane("XY")
         .box(RIB_W, RIB_SPAN, RIB_H + RIB_EMBED)
         .translate((x, 0.0, T + (RIB_H - RIB_EMBED) / 2.0)))
    ribs = r if ribs is None else ribs.union(r)

# top jaw, ribs pointing down, offset half a pitch so they interlock
for x in [36.5, 41.5, 46.5, 51.5, 56.5, 61.5]:
    zf = z_underside(x)
    r = (cq.Workplane("XY")
         .box(RIB_W, RIB_SPAN, RIB_H + RIB_EMBED)
         .translate((x, 0.0, zf - (RIB_H - RIB_EMBED) / 2.0)))
    ribs = r if ribs is None else ribs.union(r)

body = body.union(ribs)

# ---- living hinge: thin the spine crown down to 1.5 mm ----------------
# annular sector cut into the concave side of the spine, centred on the crown
A1 = math.radians(180.0 - 25.0)
A2 = math.radians(180.0 + 25.0)

def pol(r, a):
    return (CX + r * math.cos(a), CZ + r * math.sin(a))

R_CUT = R_OUT - HINGE  # 4.5 -> remaining wall 1.5 mm at the crown

hinge_cut = (
    cq.Workplane("XZ")
    .moveTo(*pol(R_CUT, A1))
    .threePointArc(pol(R_CUT, math.pi), pol(R_CUT, A2))
    .lineTo(*pol(R_IN, A2))
    .threePointArc(pol(R_IN, math.pi), pol(R_IN, A1))
    .close()
    .extrude(W / 2.0 + 1.0, both=True)
)

result = body.cut(hinge_cut)

# ---- soften the mouth so a bag feeds in and nothing is knife-edged -----
result = result.edges(
    cq.selectors.BoxSelector((69.9, -20.0, -1.0), (71.0, 20.0, 13.0))
).fillet(0.6)