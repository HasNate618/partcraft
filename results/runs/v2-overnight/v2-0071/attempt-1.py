import cadquery as cq
from math import cos, pi

# ------------------------------------------------------------------
# Threaded sealing cap for 1/2" copper pipe (OD 15.875 mm)
# All dimensions in mm.
# ------------------------------------------------------------------

pipe_od  = 15.875          # 1/2" type L/M copper pipe outside diameter
clear    = 0.45            # diametral clearance so cap slips over pipe end
bore_d   = pipe_od + clear # thread minor diameter (inside the cap)
bore_r   = bore_d / 2.0

pitch    = 2.0             # coarse single-start thread pitch
t_depth  = 1.0             # radial thread depth
thread_l = 9.0             # usable threaded length inside the cap
z0       = 1.0             # helix start height above the open mouth

cap_h    = 16.0            # overall cap height
top_t    = 4.0             # closed-end (top) wall thickness
bore_dep = cap_h - top_t   # blind bore depth = 12 mm

hex_af   = 26.0            # wrench across-flats size
hex_cr   = (hex_af / 2.0) / cos(pi / 6.0)   # hex circumradius

# ---------------- cap body: hexagonal prism, chamfered ------------
body = (
    cq.Workplane("XY")
    .polygon(6, 2 * hex_cr)
    .extrude(cap_h)
    .edges(">Z").chamfer(1.5)     # top edge break
    .edges("<Z").chamfer(1.0)     # mouth edge break
)

# ---------------- blind bore ---------------------------------------
bore = cq.Workplane("XY").circle(bore_r).extrude(bore_dep)
body = body.cut(bore)

# ---------------- lead-in chamfer at the mouth ---------------------
mouth = cq.Solid.makeCone(bore_r + 1.6, bore_r, 1.6,
                          cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
body = body.cut(cq.Workplane("XY").add(mouth))

# ---------------- internal thread: sweep a triangular groove -------
helix = cq.Wire.makeHelix(pitch, thread_l + pitch, bore_r,
                          center=cq.Vector(0, 0, z0))

# triangle in the XZ plane at the helix start point (bore_r, 0, z0);
# base sits slightly inside the bore wall, apex cuts 1 mm outward
prof_pts = [(-0.2, -pitch * 0.48), (t_depth, 0.0), (-0.2, pitch * 0.48)]
profile = (
    cq.Workplane("XZ", origin=(bore_r, 0, z0))
    .polyline(prof_pts)
    .close()
)
thread_cutter = profile.sweep(cq.Workplane("XY").add(helix), isFrenet=True)
body = body.cut(thread_cutter)

result = body