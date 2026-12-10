import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
top_r    = 40.0      # 80 mm mouth diameter
spout_r  = 6.0       # 12 mm spout outer diameter
bore_r   = 4.0       # 8 mm bore (2 mm wall)
H        = 60.0      # overall height
spout_h  = 25.0      # straight spout length
wall     = 2.0       # wall thickness
vent_r   = 1.5       # vent groove half-width -> 3 mm wide
vent_d   = 1.0       # vent groove depth into the bore wall

# ---- inner cone = outer cone offset 2 mm along its inward normal ----
dx, dz = top_r - spout_r, H - spout_h
L      = math.hypot(dx, dz)
ux, uz = dx / L, dz / L
nx, nz = -dz / L, dx / L                      # inward normal of the outer cone
c1x, c1z = spout_r + wall * nx, spout_h + wall * nz   # top of bore wall

inner_top_r = c1x + (H - c1z) / uz * ux       # inner radius at the rim
z_bore      = c1z + (bore_r - c1x) / ux * uz  # where inner cone meets the bore
print("inner_top_r", round(inner_top_r, 3), "z_bore", round(z_bore, 3))

outline = [
    (bore_r,   0.0),
    (spout_r,  0.0),
    (spout_r,  spout_h),
    (top_r,    H),
    (inner_top_r, H),
    (bore_r,   z_bore),
]

funnel = (cq.Workplane("XZ")
          .polyline(outline).close()
          .revolve(360, (0, 0, 0), (0, 0, 1)))

# soften the outside corner where the spout meets the cone
funnel = funnel.edges(cq.selectors.NearestToPointSelector((spout_r, 0, spout_h))).fillet(1.5)
# lead-in chamfer on the spout tip for easy insertion into a 20 mm bottle neck
funnel = funnel.edges(cq.selectors.NearestToPointSelector((spout_r, 0, 0))).chamfer(0.6)

# ---- 3 mm wide air-vent groove in the bore wall, open at the spout tip ----
groove_cx = bore_r + vent_d - vent_r          # 3.5 mm
groove = (cq.Workplane("XY")
          .workplane(offset=-1.0)
          .center(groove_cx, 0.0)
          .circle(vent_r)
          .extrude(36.0))

result = funnel.cut(groove)