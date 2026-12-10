import math
import cadquery as cq

# ---------------- dimensions (mm) ----------------
PLATE_D = 60.0      # backplate diameter
PLATE_T = 6.0       # backplate thickness
RIM_CH  = 1.2       # front rim chamfer
BACK_CH = 0.7       # wall-side chamfer
SCREW_Z = 20.0      # screw hole offset from plate centre
SCREW_D = 4.6       # screw clearance hole (M4 / No.8)
CSK_D   = 9.5       # countersink diameter
CSK_ANG = 45.0      # countersink half angle

X0      = 1.0       # arm start plane, inside the plate
ARC_LEN = 50.0      # developed length of the arm centreline
A0      = 33.0      # arm elevation above horizontal near the plate
A1      = 52.0      # arm elevation above horizontal at the tip
R_BASE  = 11.0      # arm radius at the plate (collar)
R_TIP   = 5.6       # arm radius near the tip
KNOB_R  = 9.0       # retaining ball at the tip
N_SEC   = 40        # loft sections

# ---------------- back plate ----------------
plate = cq.Workplane("YZ").circle(PLATE_D / 2).extrude(PLATE_T)
plate = plate.faces(">X").edges().chamfer(RIM_CH)
plate = plate.faces("<X").edges().chamfer(BACK_CH)

# ---------------- arm centreline ----------------
# elevation angle: 0 deg at the plate (blends into the wall face),
# rising smoothly to A1 at the tip -> gives a fillet-like root.
N = 400
ds = ARC_LEN / N
xs, zs, angs = [], [], []
x, z = X0, 0.0
for i in range(N + 1):
    s = i * ds
    a_full = A0 + (A1 - A0) * s / ARC_LEN
    a = math.radians(a_full * (1.0 - math.exp(-s / 5.0)))
    xs.append(x)
    zs.append(z)
    angs.append(a)
    x += math.cos(a) * ds
    z += math.sin(a) * ds

# ---------------- lofted tapered arm ----------------
sections = []
for i in range(N_SEC):
    idx = int(round(i * N / (N_SEC - 1)))
    s = idx * ds
    r = R_TIP + (R_BASE - R_TIP) * math.exp(-s / 9.0)
    a = angs[idx]
    nrm = cq.Vector(math.cos(a), 0.0, math.sin(a))
    sections.append(cq.Wire.makeCircle(r, cq.Vector(xs[idx], 0.0, zs[idx]), nrm))

arm = cq.Solid.makeLoft(sections, ruled=False)
knob = cq.Solid.makeSphere(KNOB_R, cq.Vector(xs[-1], 0.0, zs[-1]))

hook = plate.val().fuse(arm).fuse(knob).clean()

# ---------------- countersunk screw holes ----------------
h_csk = (CSK_D / 2 + 1.0) / math.tan(math.radians(CSK_ANG))
cutters = []
for zc in (SCREW_Z, -SCREW_Z):
    thru = (
        cq.Workplane("YZ")
        .workplane(offset=-2.0)
        .center(0.0, zc)
        .circle(SCREW_D / 2)
        .extrude(PLATE_T + 4.0)
    ).val()
    csk = cq.Solid.makeCone(
        CSK_D / 2 + 1.0, 0.0, h_csk,
        pnt=cq.Vector(PLATE_T + 1.0, 0.0, zc),
        dir=cq.Vector(-1.0, 0.0, 0.0),
    )
    cutters.append(thru.fuse(csk))

hook = hook.cut(cutters[0].fuse(cutters[1])).clean()

result = cq.Workplane(obj=hook)