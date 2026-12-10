import cadquery as cq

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

body = prof.extrude(W, both=True)

# ---- ribbed grip pads on the inside faces ------------------------------
RIB_H     = 0.6    # rib height above the jaw face
RIB_EMBED = 0.25   # embedded into the jaw so the union is solid
RIB_W     = 1.2    # rib width along the clip
RIB_SPAN  = W - 2.0  # rib length across the clip (1 mm border each side)

def z_underside(x):
    """z of the top-jaw underside at station x (linear taper)."""
    return (T + 2.0 * R_IN) + (Z_MOUTH_LOW - (T + 2.0 * R_IN)) * (x - CX) / (L - CX)

ribs = None
# bottom jaw, ribs pointing up
for x in [34.0, 39.0, 44.0, 49.0, 54.0, 59.0, 66.0 - 2.0]:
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
    ribs = ribs if ribs is None else ribs.union(r)

result = body.union(ribs)