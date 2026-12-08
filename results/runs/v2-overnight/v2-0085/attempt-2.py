import cadquery as cq

# ---- Camera mount: printed 1/4-20 female thread -> standard cold shoe ----
# All dimensions in mm.

# Base plate that the tripod screw threads into
base_w, base_d, base_h = 26.0, 24.0, 9.0

# Cold shoe block on top (standard mic cold-shoe proportions)
shoe_w, shoe_d, shoe_h = 22.0, 20.0, 5.5
chan_w = 19.0    # channel width between the rails
lip_w  = 16.6    # top opening; rails overhang 1.2 mm each side to grip the mic foot
floor_t = 1.5    # channel floor thickness
deep_t  = 2.8    # height of the wide lower part of the T-slot

# 1/4-20 tripod screw, printed internal thread
pitch  = 25.4 / 20.0   # 1.27 mm
bore_r = 2.60          # minor radius of the internal thread
maj_r  = 3.20          # groove outer radius (clearance over 6.35 major dia)
hole_d = 9.0           # blind thread depth from the bottom face

# --- base plate with rounded corners ---
base = cq.Workplane("XY").box(base_w, base_d, base_h, centered=(True, True, False))
base = base.edges("|Z").fillet(2.0)

# --- cold shoe block ---
shoe = (cq.Workplane("XY", origin=(0, 0, base_h))
        .box(shoe_w, shoe_d, shoe_h, centered=(True, True, False))
        .edges("|Z").fillet(1.0))

body = base.union(shoe)

# --- T-slot channel: wide lower channel + narrower top opening (inward lips) ---
z0 = base_h + floor_t
body = body.cut(cq.Workplane("XY", origin=(0, 0, z0))
                .box(chan_w, shoe_d + 2, deep_t, centered=(True, True, False)))
body = body.cut(cq.Workplane("XY", origin=(0, 0, z0 + deep_t))
                .box(lip_w, shoe_d + 2, shoe_h - deep_t - floor_t + 0.5,
                     centered=(True, True, False)))

# --- blind bore for the 1/4-20 screw ---
body = body.cut(cq.Workplane("XY").circle(bore_r).extrude(hole_d))

# --- helical thread groove (60 deg-ish triangular profile swept along helix) ---
helix = cq.Wire.makeHelix(pitch, hole_d + 0.6, bore_r - 0.1)
prof = (cq.Workplane("XZ")
        .polyline([(bore_r - 0.1, -0.6 * pitch), (maj_r, 0.0), (bore_r - 0.1, 0.6 * pitch)])
        .close())
thread = prof.sweep(cq.Workplane("XY").newObject([helix]), isFrenet=True)
body = body.cut(thread.translate((0, 0, -0.6)))

# --- lead-in chamfer at the hole mouth ---
body = body.cut(cq.Workplane("XY").circle(maj_r + 0.5)
                .workplane(offset=1.1).circle(bore_r).loft())

result = body