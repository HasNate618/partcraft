import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W      = 246.0          # overall width  (X)
D      = 200.0          # overall depth  (Y), front lip at y=0
T      = 5.0            # vertical panel thickness
TD     = 4.5            # deck plate thickness
HF     = 18.0           # deck top height at the front edge
ANG    = 18.0           # deck tilt (degrees)
LIP_T  = 8.0            # front lip thickness (Y)
LIP_H  = 11.0           # lip height above front deck edge

ANG_R  = math.radians(ANG)
TAN    = math.tan(ANG_R)
HB     = HF + D * TAN           # deck top height at the back
dv     = TD / math.cos(ANG_R)   # vertical thickness of the inclined deck

# ---------------- helper ----------------
def prism_x(pts, x0, x1):
    """Extrude a YZ profile from x0 to x1."""
    return (cq.Workplane("YZ").polyline(pts).close()
            .extrude(x1 - x0).translate((x0, 0, 0)))

def box_at(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=(False, False, False))
            .translate((x0, y0, z0)))

# ---------------- outer wedge ----------------
outer_prof = [(0, 0), (D, 0), (D, HB), (0, HF)]
part = prism_x(outer_prof, -W / 2, W / 2)

# ---------------- hollow out under the deck (2 bays, 3 panels) --------
cav = [(0, -3), (D, -3), (D, HB - dv), (0, HF - dv)]
part = part.cut(prism_x(cav, -W / 2 + T, -T / 2))      # left bay
part = part.cut(prism_x(cav, T / 2, W / 2 - T))        # right bay

# ---------------- front lip (stops the laptop sliding) ----------------
part = part.union(box_at(-W / 2, W / 2, 0.0, LIP_T, 0.0, HF + LIP_H))

# ---------------- ventilation / lightening windows in the deck --------
y0w, y1w = LIP_T + 32.0, D - 32.0
part = part.cut(box_at(-W / 2 + T + 22, -T / 2 - 22, y0w, y1w, -20, 300))
part = part.cut(box_at(T / 2 + 22, W / 2 - T - 22, y0w, y1w, -20, 300))

# ---------------- triangular lightening holes in all three panels -----
tri = [(40, 12), (D - 22, 12), (D - 22, 76)]
part = part.cut(prism_x(tri, -W / 2 - 3, W / 2 + 3))

# ---------------- soften the exposed edges ----------------
back_edge = part.edges(cq.selectors.BoxSelector(
    (-W / 2 - 1, D - 0.6, HB - 0.6), (W / 2 + 1, D + 0.6, HB + 0.6)))
part = part.fillet(8.0, back_edge)
lip_edge = part.edges(cq.selectors.BoxSelector(
    (-W / 2 - 1, -0.6, HF + LIP_H - 0.6), (W / 2 + 1, 0.6, HF + LIP_H + 0.6)))
part = part.fillet(2.5, lip_edge)

# ---------------- tidy up ----------------
result = part.solids().clean()