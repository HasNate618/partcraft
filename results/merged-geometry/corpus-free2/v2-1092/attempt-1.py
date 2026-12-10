import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
AF = 26.0                          # hex across flats
HEX_H = 16.0                       # hex body height
DISC_D = 24.0                      # knurled disc diameter
DISC_H = 7.0                       # knurled disc thickness
TOTAL_H = HEX_H + DISC_H           # 23
PITCH = 1.25                       # M8 coarse pitch
R_MAJ = 4.0                        # thread major radius (nut root)
R_MIN = (8.0 - 1.0825 * PITCH) / 2.0   # 3.3235  nut crest radius
HEX_CIRC_D = AF / math.cos(math.radians(30.0))

# ---------------- hex body ----------------
body = cq.Workplane("XY").polygon(6, HEX_CIRC_D).extrude(HEX_H)
# small break on the bottom (print) face perimeter
body = body.faces("<Z").edges().chamfer(0.6)

# ---------------- knurled disc on top ----------------
disc = cq.Workplane("XY").workplane(offset=HEX_H).circle(DISC_D / 2.0).extrude(DISC_H)
body = body.union(disc)

# ---------------- straight knurl on disc OD ----------------
N_K = 24
R_CUT = 1.0
DEPTH = 0.7
rc = DISC_D / 2.0 + R_CUT - DEPTH
pts = [
    (rc * math.cos(math.radians(i * 360.0 / N_K)), rc * math.sin(math.radians(i * 360.0 / N_K)))
    for i in range(N_K)
]
knurl = (
    cq.Workplane("XY")
    .workplane(offset=HEX_H - 1.0)
    .pushPoints(pts)
    .circle(R_CUT)
    .extrude(DISC_H + 2.0)
)
body = body.cut(knurl)

# ---------------- bore: lead-in chamfer + through hole ----------------
bore = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(4.30, 0.0)                 # countersunk entry, printable ~39 deg
    .lineTo(R_MIN, 1.2)
    .lineTo(R_MIN, TOTAL_H - 0.6)      # minor-diameter bore
    .lineTo(4.15, TOTAL_H)             # top break
    .lineTo(0.0, TOTAL_H)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)
body = body.cut(bore)

# ---------------- M8x1.25 internal thread (helical groove) ----------------
w_top = 0.078                      # half axial width at major radius
w_bot = 0.547                      # half axial width at minor radius
zc = -0.6                          # helix start below the part
r_helix = (R_MIN + R_MAJ) / 2.0

helix = cq.Wire.makeHelix(PITCH, TOTAL_H + 0.9, r_helix, cq.Vector(0, 0, zc))
profile = (
    cq.Workplane("XZ")
    .moveTo(R_MIN, zc - w_bot)
    .lineTo(R_MAJ, zc - w_top)
    .lineTo(R_MAJ, zc + w_top)
    .lineTo(R_MIN, zc + w_bot)
    .close()
    .wire()
)
thread_tool = profile.sweep(helix, isFrenet=True)
body = body.cut(thread_tool)

result = body