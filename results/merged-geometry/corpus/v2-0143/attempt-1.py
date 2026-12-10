import cadquery as cq
from math import radians, sin, cos

# ---------------- parameters (mm) ----------------
PLATE_W, PLATE_H, PLATE_T = 70.0, 64.0, 8.0   # wall plate
CORNER_R = 9.0
SCREW_D, CSK_D, HOLE_Y = 4.5, 8.6, 22.0       # M4 countersunk clearance

PRONG_D = 12.0        # prong tube diameter
ARC_R   = 60.0        # prong centreline arc radius
TILT    = 45.0        # tip angle from the wall normal (max overhang, prints support-free)
BASE_X  = 22.0        # prong offset from plate centreline
BASE_Y  = -6.0        # prong base height (from plate centre)
EMBED   = 3.0         # how deep the prong root sits inside the plate

pr = PRONG_D / 2.0
z0 = PLATE_T - EMBED
t  = radians(TILT)
mid = (BASE_Y + ARC_R * (1 - cos(t / 2)), z0 + ARC_R * sin(t / 2))
end = (BASE_Y + ARC_R * (1 - cos(t)),     z0 + ARC_R * sin(t))

# ---------------- wall plate with countersunk screw holes ----------------
plate = (
    cq.Workplane("XY")
    .rect(PLATE_W, PLATE_H)
    .extrude(PLATE_T)
    .edges("|Z").fillet(CORNER_R)
    .faces(">Z").workplane()
    .pushPoints([(0, -HOLE_Y), (0, HOLE_Y)])
    .cskHole(SCREW_D, CSK_D, 90)
)

# ---------------- one prong: arc starting perpendicular to the plate ----------------
path  = cq.Workplane("YZ").moveTo(BASE_Y, z0).threePointArc(mid, end)
prong = cq.Workplane("XY", origin=(0, BASE_Y, z0)).circle(pr).sweep(path, isFrenet=True)
prong = prong.union(cq.Workplane("XY", origin=(0, end[0], end[1])).sphere(pr))

# tapered root collar spreading the load into the plate
collar = (
    cq.Workplane("XY", origin=(0, BASE_Y, PLATE_T - 1.0))
    .circle(9.0)
    .workplane(offset=7.0)
    .circle(pr)
    .loft(ruled=True)
)

hook  = prong.union(collar).translate((BASE_X, 0, 0))
hook2 = hook.mirror("YZ")

result = plate.union(hook).union(hook2)