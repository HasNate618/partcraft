import cadquery as cq
import math

# ---------------- Parameters ----------------
plate_t = 6.0          # wing plate thickness, printed flat on the bed
hub_r = 9.5            # central hub radius
wing_amp = 19.0        # wing length beyond hub
boss_r = 7.2           # raised threaded collar radius
boss_h = 3.0           # collar height above plate
thread_len = plate_t + boss_h   # 9 mm engagement
pitch = 1.0            # M6 coarse pitch
minor_r = 2.60         # internal thread crest radius (5.2 mm dia)
major_r = 3.25         # internal thread root radius (6.5 mm dia clearance)
helix_r = 2.90

# ---------------- Butterfly plan outline ----------------
# Smooth two-lobed outline: broad round wings with a narrow waist.
pts = []
n = 240
for i in range(n):
    a = 2.0 * math.pi * i / n
    r = hub_r + wing_amp * (math.cos(a) ** 4)
    pts.append((r * math.cos(a), r * math.sin(a)))

body = cq.Workplane("XY").polyline(pts).close().extrude(plate_t)

# Raised threaded collar on top, keeping the underside perfectly flat.
collar = (
    cq.Workplane("XY")
    .workplane(offset=plate_t)
    .circle(boss_r)
    .extrude(boss_h)
)
body = body.union(collar)

# ---------------- Grip grooves ----------------
# Shallow transverse grooves on each wing top for finger grip.
for x in (13.0, 17.0, 21.0):
    for s in (-1.0, 1.0):
        groove = (
            cq.Workplane("XY")
            .box(1.5, 28.0, 2.0)
            .translate((s * x, 0.0, plate_t - 0.4))
        )
        body = body.cut(groove)

# ---------------- M6 internal thread ----------------
# Start from the minor-diameter bore, then cut a helical V-groove outward
# to the major diameter. This leaves a proper internal thread.
bore = (
    cq.Workplane("XY")
    .workplane(offset=-0.5)
    .circle(minor_r)
    .extrude(thread_len + 1.0)
)
body = body.cut(bore)

helix = cq.Wire.makeHelix(pitch=pitch, height=thread_len + 0.4, radius=helix_r)
thread_profile = (
    cq.Workplane("XZ")
    .moveTo(major_r + 0.05, -0.50)
    .lineTo(major_r + 0.05, 0.50)
    .lineTo(minor_r - 0.05, 0.0)
    .close()
)
thread_cut = thread_profile.sweep(helix, isFrenet=True, makeSolid=True)
body = body.cut(thread_cut)

# ---------------- Hole entry chamfers ----------------
# Top countersink helps start the bolt and cleans the thread run-out.
top_chamfer = (
    cq.Workplane("XY")
    .workplane(offset=thread_len - 1.0)
    .circle(major_r)
    .workplane(offset=1.0)
    .circle(major_r + 1.1)
    .loft()
)
body = body.cut(top_chamfer)

bottom_chamfer = (
    cq.Workplane("XY")
    .workplane(offset=-0.01)
    .circle(major_r + 0.8)
    .workplane(offset=0.8)
    .circle(major_r)
    .loft()
)
body = body.cut(bottom_chamfer)

result = thread_cut.clean()