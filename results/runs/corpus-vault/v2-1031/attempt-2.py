import cadquery as cq
import math

# =====================================================================
#  Hand-tight replacement fuel cap for a small generator fuel tank.
#  Assumed filler neck (edit this block if yours differs):
#     neck thread crest dia. 38.1 mm (1.5"), thread depth 1.5 mm,
#     coarse 4 mm pitch -> printable and self-cleaning.
#  Print orientation: top plate flat on the bed, open side up.
# =====================================================================
NECK_MAJOR_D  = 38.1      # filler-neck thread crest diameter
NECK_THREAD_D = 1.5       # filler-neck thread depth
PITCH         = 4.0       # coarse pitch

SKIRT_R  = 30.0           # cap outside radius (60 mm across -> good hand grip)
SKIRT_H  = 22.0           # skirt height
TOP_T    = 6.0            # top plate thickness
CAP_H    = SKIRT_H + TOP_T

CAP_ROOT_R  = 19.35       # cap bore / internal thread root radius
CAP_CREST_R = 17.90       # internal thread crest radius
PITCH_R     = NECK_MAJOR_D / 2.0 - NECK_THREAD_D / 2.0     # 18.30

GASKET_R1, GASKET_R2, GASKET_D = 18.0, 21.5, 2.0           # O-ring / cut gasket seat
VENT_OFF, VENT_D               = 8.0, 2.0                  # tank vent
N_FLUTES, FLUTE_R, FLUTE_C     = 20, 2.0, 30.8             # knurl grip

FLANK = math.tan(math.radians(30.0))   # 60 deg included thread angle
CL    = 0.125                          # printing clearance per flank

def g_half(r):
    """axial half-width of the helical groove that forms the internal thread"""
    return (PITCH / 4.0) - (r - PITCH_R) * FLANK + CL

gc, gr = g_half(CAP_CREST_R), g_half(CAP_ROOT_R)

# ---------------- cap body ----------------
body = cq.Workplane("XY").circle(SKIRT_R).extrude(CAP_H)
body = body.cut(cq.Workplane("XY").circle(CAP_ROOT_R).extrude(SKIRT_H))

# ---------------- internal helical thread ----------------
r_mid = 0.5 * (CAP_ROOT_R + CAP_CREST_R)
helix = cq.Wire.makeHelix(pitch=PITCH, height=14.0, radius=r_mid)
prof = (cq.Workplane("XZ")
        .moveTo(CAP_CREST_R, -gc)
        .lineTo(CAP_ROOT_R, -gr)
        .lineTo(CAP_ROOT_R,  gr)
        .lineTo(CAP_CREST_R,  gc)
        .close())
groove = prof.sweep(helix, isFrenet=True)
body = body.cut(groove)

# ---------------- lead-in chamfer on the thread entry ----------------
entry = cq.Solid.makeCone(CAP_ROOT_R + 1.2, CAP_ROOT_R, 2.0).translate(cq.Vector(0, 0, 1.0))
body = body.cut(entry)

# ---------------- gasket seat in the underside of the top plate ----------------
seat = (cq.Workplane("XY", origin=(0, 0, SKIRT_H - GASKET_D))
        .circle(GASKET_R2).circle(GASKET_R1).extrude(GASKET_D))
body = body.cut(seat)

# ---------------- knurl flutes around the skirt ----------------
flutes = None
for i in range(N_FLUTES):
    f = (cq.Workplane("XY").center(FLUTE_C, 0).circle(FLUTE_R).extrude(SKIRT_H)
         .rotate((0, 0, 0), (0, 0, 1), i * 360.0 / N_FLUTES))
    flutes = f if flutes is None else flutes.union(f)
body = body.cut(flutes)

# ---------------- soften the rims ----------------
body = body.faces("<Z").edges().chamfer(0.8)
body = body.faces(">Z").edges().chamfer(2.5)

# ---------------- tank vent through the top plate ----------------
body = body.cut(cq.Workplane("XY", origin=(VENT_OFF, 0, 0)).circle(VENT_D / 2.0).extrude(CAP_H + 2))
body = body.cut(cq.Solid.makeCone(VENT_D / 2.0, 3.0, 1.6)
                .translate(cq.Vector(VENT_OFF, 0, CAP_H - 0.8)))

result = body.clean()