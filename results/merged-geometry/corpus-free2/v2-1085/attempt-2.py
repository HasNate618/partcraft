import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
P = 0.8                 # M5 coarse pitch
L_THREAD = 18.0         # threaded length
R_MAJ = 2.5             # M5 major radius
R_MINOR = 2.07          # M5 minor radius (core)
R_CREST = 2.49          # modelled crest, just under major dia
HEAD_R = 7.0            # 14 mm head
HEAD_H = 10.0
Z_THREAD_START = 12.0   # thread starts 18 mm below the 30 mm tip
TIP_Z = 30.0

# ---------------- body of revolution: head + 2 mm base fillet + shank ----------------
body = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(HEAD_R, 0)                                 # head bottom face (on the bed)
    .lineTo(HEAD_R, HEAD_H - 0.7)                      # head OD
    .lineTo(HEAD_R - 0.7, HEAD_H)                      # 0.7 mm top chamfer
    .lineTo(4.5, HEAD_H)                               # head top face
    .threePointArc((3.08579, 10.58579), (2.5, 12.0))   # R2 fillet at the head base
    .lineTo(2.5, TIP_Z)                                # plain shank
    .lineTo(0, TIP_Z)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
).val()

# ---------------- drop the threaded zone down to the core diameter ----------------
tube = (
    cq.Workplane("XY")
    .workplane(offset=Z_THREAD_START)
    .circle(3.2)
    .circle(R_MINOR)
    .extrude(30.0)
).val()
part = body.cut(tube)

# ---------------- helical M5 thread ridge ----------------
helix = cq.Wire.makeHelix(pitch=P, height=L_THREAD, radius=2.2)
prof = (
    cq.Workplane("XZ")
    .polyline([(1.90, -0.30), (R_CREST, -0.05), (R_CREST, 0.05), (1.90, 0.30)])
    .close()
)
thread = prof.sweep(helix, makeSolid=True, isFrenet=True).translate((0, 0, Z_THREAD_START)).val()
part = part.fuse(thread)

# ---------------- 45 deg x 1 mm chamfered tip (trims the thread crests) ----------------
tipcut = (
    cq.Workplane("XZ")
    .moveTo(1.5, 30.0)
    .lineTo(2.5, 29.0)
    .lineTo(3.2, 29.0)
    .lineTo(3.2, 32.0)
    .lineTo(1.5, 32.0)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
).val()
part = part.cut(tipcut)

# ---------------- straight knurl: 16 vertical flutes in the head ----------------
for i in range(16):
    a = 2 * math.pi * i / 16.0
    c = cq.Solid.makeCylinder(
        0.9, 10.1, cq.Vector(7.1 * math.cos(a), 7.1 * math.sin(a), 0.4), cq.Vector(0, 0, 1)
    )
    part = part.cut(c)

part = part.clean()
solids = part.Solids()
result = max(solids, key=lambda s: s.Volume())