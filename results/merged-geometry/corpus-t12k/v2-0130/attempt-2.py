import cadquery as cq
import math

# ---------------------------------------------------------------
# Tea-towel hook for an oven door handle
#   - snap-on C-clip that grips the round handle bar (bar axis = Y)
#   - open U "basket" hanging below on two side straps, so a towel
#     dropped in it can no longer slide off the handle
# Everything is a planar profile extruded across Y => prints flat
# on its side with no supports.
# ---------------------------------------------------------------

W = 16.0                    # part width along the handle bar

# --- snap clip on the bar -------------------------------------
BAR_D   = 20.0              # assumed oven handle bar diameter
CLR     = 0.3
IN_R    = BAR_D / 2 + CLR   # 10.3
WALL    = 3.0
OUT_R   = IN_R + WALL       # 13.3
CLIP_OPEN = 66.0            # half-angle of the mouth (deg, from +Z)
                            # mouth gap = 2*IN_R*sin(66) = 18.8 -> snaps
                            # over a 20 mm bar with ~1.2 mm of flex

# --- towel basket ---------------------------------------------
HOOK_CX, HOOK_CZ = 0.0, -30.0
HOOK_OUT = 15.5
HOOK_IN  = 11.5
HOOK_OPEN = 52.0            # half-angle of open top (deg, from +Z)
                            # inner chamber d=23, top gap = 18.1

def ring(ro, ri, half_mouth, w=W):
    """annulus in the XZ plane with a wedge removed at the top (+Z)"""
    body = (cq.Workplane("XZ").circle(ro).circle(ri)
            .extrude(w / 2.0, both=True))
    a = math.radians(half_mouth)
    R = ro * 3.0
    wedge = (cq.Workplane("XZ")
             .polyline([(0, 0),
                        (R * math.sin(a),  R * math.cos(a)),
                        (-R * math.sin(a), R * math.cos(a))])
             .close()
             .extrude(w * 2.0, both=True))
    return body.cut(wedge)

clip = ring(OUT_R, IN_R, CLIP_OPEN)
hook = ring(HOOK_OUT, HOOK_IN, HOOK_OPEN).translate((HOOK_CX, 0, HOOK_CZ))

# --- side straps joining clip to basket -----------------------
def strap(sign):
    pts = [(9.6, -6.0), (11.6, -6.0), (12.9, -10.0),
           (12.9, -24.0), (9.6, -24.0)]
    pts = [(sign * x, z) for (x, z) in pts]
    if sign < 0:
        pts = pts[::-1]
    return (cq.Workplane("XZ").polyline(pts).close()
            .extrude(14.0 / 2.0, both=True))

part = clip.union(hook).union(strap(1)).union(strap(-1)).clean()

# --- lead-in rounding on the clip's snap-on mouth tips -------
tip_zone = cq.selectors.AndSelector(
    cq.selectors.BoxSelector((-13.6, -9.0, 3.0), (13.6, 9.0, 6.2)),
    cq.selectors.ParallelDirSelector((0.0, 1.0, 0.0)))
try:
    part = part.edges(tip_zone).fillet(1.0)
except Exception:
    pass

result = part