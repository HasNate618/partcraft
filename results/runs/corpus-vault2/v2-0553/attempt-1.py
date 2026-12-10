import cadquery as cq
import math
from cadquery.selectors import BoxSelector

# ---------------- Parameters (mm) ----------------
W_TOP  = 450.0    # width of the top surface
W_BOT  = 550.0    # width of the base (walls splay outward)
DEPTH  = 240.0    # front-to-back depth
HEIGHT = 90.0     # overall height
T_TOP  = 12.0     # top plate thickness
T_WALL = 6.0      # side wall thickness (perpendicular to the sloped face)

hb, ht = W_BOT / 2.0, W_TOP / 2.0
roof_z = HEIGHT - T_TOP          # 78 -> underside of the top plate

# Right-hand side wall: slope vector bottom->top and its inward unit normal
ux, uz = ht - hb, HEIGHT         # (-50, 90)
L = math.hypot(ux, uz)
inx, inz = -uz / L, ux / L       # inward normal of the sloped face
m = ux / uz                      # dx/dz along the wall face

# Inner wall face = outer face offset T_WALL along the inward normal
px, pz = hb + T_WALL * inx, T_WALL * inz
xb = px - pz * m                 # cavity half-width at z = 0
xt = px + (roof_z - pz) * m      # cavity half-width at the roof underside

# ---- Outer prism (trapezoidal cross-section in XZ, extruded through Y) ----
outer = (cq.Workplane("XZ")
         .polyline([(-hb, 0.0), (hb, 0.0), (ht, HEIGHT), (-ht, HEIGHT)]).close()
         .extrude(DEPTH / 2.0, both=True))

# ---- Inner cavity (open front, back and bottom) ----
cavity = (cq.Workplane("XZ")
          .polyline([(-xb, 0.0), (xb, 0.0), (xt, roof_z), (-xt, roof_z)]).close()
          .extrude(DEPTH / 2.0 + 5.0, both=True))

result = outer.cut(cavity)

# ---- Fillet where the walls meet the underside of the top (stress relief) ----
inner_sel = BoxSelector((-xt - 1, -DEPTH, roof_z - 1), (xt + 1, DEPTH, roof_z + 1), boundingbox=False)
result = result.edges(inner_sel).fillet(4.0)

# ---- Round over the top perimeter ----
top_sel = BoxSelector((-ht - 1, -DEPTH - 1, HEIGHT - 1), (ht + 1, DEPTH + 1, HEIGHT + 1), boundingbox=False)
result = result.edges(top_sel).fillet(3.0)