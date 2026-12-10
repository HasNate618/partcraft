import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
top_r   = 40.0     # 80 mm mouth diameter
spout_r = 6.0      # 12 mm spout outer diameter
wall    = 2.0      # 2 mm wall
bore_r  = spout_r - wall   # 8 mm bore
H       = 60.0     # overall height
spout_h = 25.0     # straight spout length
rf      = 2.0      # outer transition radius spout -> cone
ch      = 0.6      # lead-in chamfer on spout tip
vent_r  = 1.5      # vent groove half width  -> 3 mm wide
vent_d  = 1.0      # vent groove depth into bore wall

# ---- inner cone = outer cone offset 2 mm along its inward normal ----
dx, dz = top_r - spout_r, H - spout_h
L      = math.hypot(dx, dz)
ux, uz = dx / L, dz / L
nx, nz = -dz / L, dx / L                       # inward normal of outer cone
c1x, c1z = spout_r + wall * nx, spout_h + wall * nz
inner_top_r = c1x + (H - c1z) / uz * ux        # inner radius at rim
z_bore      = c1z + (bore_r - c1x) / ux * uz   # inner cone meets bore

# ---- fillet arc tangent to spout wall (x=spout_r) and cone line ----
cx_top = spout_r + rf                          # arc centre x (in the air region)
cz_top = spout_h + rf * (uz - 1.0) / ux        # arc centre z
t1 = (spout_r, cz_top)                         # tangent point on spout wall
d  = (rf * ux + (cz_top - spout_h) * uz)
t2 = (spout_r + d * ux, spout_h + d * uz)      # tangent point on cone
a1  = math.pi                                   # tangent point on the spout wall
a2  = math.atan2(t2[1] - cz_top, t2[0] - cx_top)
am  = 0.5 * (a1 + a2)
mid = (cx_top + rf * math.cos(am), cz_top + rf * math.sin(am))

# ---------------- revolved profile (r, z), closed -------------------
prof = cq.Workplane("XZ").moveTo(bore_r, 0.0)
prof = prof.lineTo(spout_r - ch, 0.0)          # spout tip face
prof = prof.lineTo(spout_r, ch)                # lead-in chamfer
prof = prof.lineTo(*t1)                        # up the spout wall
prof = prof.threePointArc(mid, t2)             # blend into the cone
prof = prof.lineTo(top_r, H)                   # outer cone
prof = prof.lineTo(inner_top_r, H)             # rim face
prof = prof.lineTo(bore_r, z_bore)             # inner cone
prof = prof.close()                            # down the bore to z=0

funnel = prof.revolve(360, (0, 0, 0), (0, 0, 1))

# ---- 3 mm wide air-vent groove in the bore wall, open at the tip ----
groove = (cq.Workplane("XY")
          .workplane(offset=-1.0)
          .center(bore_r + vent_d - vent_r, 0.0)
          .circle(vent_r)
          .extrude(36.0))

result = funnel.cut(groove)