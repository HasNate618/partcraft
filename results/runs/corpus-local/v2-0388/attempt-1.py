import cadquery as cq
import math

# ---------------- primary dimensions (mm) ----------------
TOP_D     = 80.0      # top diameter
TOTAL_H   = 60.0      # overall height
SPOUT_OD  = 12.0      # spout outer diameter
WALL      = 2.0       # wall thickness (measured normal to surface)
SPOUT_LEN = 25.0      # straight spout length below the cone

TOP_R   = TOP_D / 2.0
SPOUT_R = SPOUT_OD / 2.0
BORE_R  = SPOUT_R - WALL          # 4.0

# ---------------- cone geometry ----------------
# outer cone line: (SPOUT_R, SPOUT_LEN) -> (TOP_R, TOTAL_H)
dr = TOP_R - SPOUT_R              # radial run
dz = TOTAL_H - SPOUT_LEN          # axial rise
L  = math.hypot(dr, dz)
ur, uz = dr / L, dz / L
nr, nz = -uz, ur                  # unit normal toward the axis (into the wall)

# inner cone line = outer line offset by WALL perpendicular to the surface
ar = SPOUT_R + WALL * nr          # radius of inner line at z = az
az = SPOUT_LEN + WALL * nz
br = ar + (TOTAL_H - az) * dr / dz      # inner radius at the top face
z_meet = az + (BORE_R - ar) * dz / dr   # z where inner cone meets the bore radius


def cyl(r, h, z0):
    return cq.Workplane("XY").add(
        cq.Solid.makeCylinder(r, h, cq.Vector(0, 0, z0), cq.Vector(0, 0, 1)))


def cone(r1, r2, h, z0):
    return cq.Workplane("XY").add(
        cq.Solid.makeCone(r1, r2, h, cq.Vector(0, 0, z0), cq.Vector(0, 0, 1)))


# outer envelope: spout cylinder + cone body
outer = cyl(SPOUT_R, SPOUT_LEN, 0.0).union(cone(SPOUT_R, TOP_R, dz, SPOUT_LEN))

# inner cavity: bore + cone cavity (meets bore tangentially at r = BORE_R)
cavity = cyl(BORE_R, z_meet + 2.0, -1.0).union(
    cone(BORE_R, br, TOTAL_H - z_meet, z_meet))

part = outer.cut(cavity)

# ---------------- air vent groove inside the spout ----------------
# 3 mm wide channel cut 1 mm into the bore wall (leaves 1 mm of material),
# running the full length of the spout and fading out in the cone.
VENT_R = 1.5                      # 3 mm diameter cutter
VENT_CX = BORE_R - VENT_R + 1.0   # deepest point at r = 5.0 -> 1 mm depth
vent = cq.Workplane("XY").add(
    cq.Solid.makeCylinder(VENT_R, 44.0, cq.Vector(VENT_CX, 0, -2.0), cq.Vector(0, 0, 1)))
part = part.cut(vent)

result = part