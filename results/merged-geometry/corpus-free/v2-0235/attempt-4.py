import cadquery as cq

# ---- Bowl geometry (mm) ----
R_BASE = 34.0        # flat base radius
R_RIM = 96.0         # outer rim radius
H = 70.0             # rim height
WALL = 5.0           # wall / floor thickness

# Outer wall = gentle bell (three point arc), steep at the base, flared at the rim
P0 = (R_BASE, 0.0)
PM = (60.0, 35.0)
P1 = (R_RIM, H)

outer = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(*P0)
    .threePointArc(PM, P1)
    .lineTo(0, H)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# Cavity: concentric arc (radius + WALL) with the same centre, so the wall is uniform
# centre of the bell arc
import math
ax, az = P0
bx, bz = PM
cx, cz = P1
d = 2 * (ax * (bz - cz) + bx * (cz - az) + cx * (az - bz))
ux = ((ax**2 + az**2) * (bz - cz) + (bx**2 + bz**2) * (cz - az) + (cx**2 + cz**2) * (az - bz)) / d
uz = ((ax**2 + az**2) * (cx - bx) + (bx**2 + bz**2) * (ax - cx) + (cx**2 + cz**2) * (bx - ax)) / d
R_out = math.hypot(ax - ux, az - uz)
R_in = R_out + WALL          # material lies outside the arc, so offset adds radius


def r_at(z, R):
    return ux - math.sqrt(R * R - (z - uz) ** 2)


Z_TOP = H + 2.0
cavity = (
    cq.Workplane("XZ")
    .moveTo(0, WALL)
    .lineTo(r_at(WALL, R_in), WALL)
    .threePointArc((r_at(0.5 * (WALL + Z_TOP), R_in), 0.5 * (WALL + Z_TOP)),
                   (r_at(Z_TOP, R_in), Z_TOP))
    .lineTo(0, Z_TOP)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

bowl = outer.cut(cavity)

# rounded lip
bowl = bowl.edges(">Z").fillet(2.0)

# softened bottom contact edge
base_sel = cq.selectors.BoxSelector((-40, -40, -0.5), (40, 40, 0.5))
bowl = bowl.edges(base_sel).fillet(3.0)

result = bowl