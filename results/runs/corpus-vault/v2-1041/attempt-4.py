import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
PITCH      = 4.0     # thread pitch
R_NUT      = 23.2    # internal thread crest radius (nut minor dia 46.4)
R_ROOT     = 24.3    # internal thread root radius  (nut major dia 48.6)
FLANK_DEG  = 40.0    # flank angle from radial plane -> 80 deg thread angle
CREST_HW   = 0.5     # half width of the crest flat
THREAD_Z0  = 1.5     # start of thread above the entry chamfer
THREAD_LEN = 18.0    # threaded length (4.5 turns)

R_SKIRT = 31.5
R_BODY  = 30.0
Z_SKIRT = 5.0
Z_BODY0 = 6.5
Z_BODY1 = 24.0
Z_TOP   = 36.0

ROOT_HW = CREST_HW + (R_ROOT - R_NUT) * math.tan(math.radians(FLANK_DEG))

# ---------------- outer shell of revolution ----------------
shell = (
    cq.Workplane("XZ")
      .moveTo(0.0, 0.0)
      .lineTo(30.7, 0.0)
      .lineTo(R_SKIRT, 0.8)
      .lineTo(R_SKIRT, Z_SKIRT)
      .lineTo(R_BODY, Z_BODY0)
      .lineTo(R_BODY, Z_BODY1)
      .threePointArc((16.16, 32.89), (0.0, Z_TOP))
      .close()
      .revolve(360.0, (0.0, 0.0), (0.0, 1.0))
)

# ---------------- decorative flutes ----------------
flutes = []
for i in range(24):
    a = 2.0 * math.pi * i / 24.0
    flutes.append(
        cq.Solid.makeCylinder(
            1.7, 14.0,
            cq.Vector(R_BODY * math.cos(a), R_BODY * math.sin(a), 8.5),
            cq.Vector(0, 0, 1),
        )
    )
shell = shell.cut(cq.Compound.makeCompound(flutes))

# ---------------- bore / internal cavity (cylinder + domed crown) ----------------
cavity = (
    cq.Workplane("XZ")
      .moveTo(0.0, -1.0)
      .lineTo(R_NUT, -1.0)
      .lineTo(R_NUT, 23.9)
      .threePointArc((12.18, 29.55), (0.0, 31.5))
      .close()
      .revolve(360.0, (0.0, 0.0), (0.0, 1.0))
)
shell = shell.cut(cavity)

# ---------------- internal thread ----------------
helix = cq.Wire.makeHelix(PITCH, THREAD_LEN, R_NUT)
p0 = helix.startPoint()
rad = cq.Vector(p0.x, p0.y, 0.0).normalized()
pl = cq.Plane(origin=p0, xDir=rad, normal=rad.cross(cq.Vector(0, 0, 1)))
profile = [
    (R_NUT - 0.4, -CREST_HW),
    (R_ROOT,      -ROOT_HW),
    (R_ROOT,       ROOT_HW),
    (R_NUT - 0.4,  CREST_HW),
]
thread = (
    cq.Workplane(pl)
      .polyline(profile).close().val()
)
thread = cq.Face.makeFromWires(thread)
thread = (
    cq.Workplane(pl)
      .newObject([thread])
      .sweep(helix, isFrenet=True)
      .translate((0, 0, THREAD_Z0))
)
shell = shell.cut(thread)

# ---------------- thread entry chamfer ----------------
shell = shell.cut(
    cq.Solid.makeCone(25.6, 22.6, 3.0, cq.Vector(0, 0, -0.6), cq.Vector(0, 0, 1))
)

result = shell.val()