import cadquery as cq

# ---------------- parameters (mm) ----------------
T = 5.0        # plate thickness
L = 65.0       # arm length
W = 28.0       # arm width
RIB_T = 6.0    # gusset rib thickness
RIB_H = 15.0   # gusset rib height above plate
RIB_U0 = 5.0   # rib start, measured along the diagonal from the outer corner
RIB_U1 = 33.0  # rib end
HOLE_D = 4.5   # clearance hole for a #8 / M4 wood screw
CSK_D = 9.5    # countersink head diameter (90 deg)

# ---------------- flat L-shaped plate ----------------
plate = (
    cq.Workplane("XY")
    .polyline([(0, 0), (L, 0), (L, W), (W, W), (W, L), (0, L)])
    .close()
    .extrude(T)
)

# round off the four outer corners of the arms (the 90 deg corner at the
# origin stays sharp so it nests tightly into the frame's inside corner)
def is_tip(e):
    c = e.center()
    return ((abs(c.x - L) < 1e-6 and abs(c.y - W) < 1e-6)
            or (abs(c.x - W) < 1e-6 and abs(c.y - L) < 1e-6)
            or (abs(c.x - L) < 1e-6 and abs(c.y) < 1e-6)
            or (abs(c.x) < 1e-6 and abs(c.y - L) < 1e-6))

plate = plate.edges("|Z").filter(is_tip).fillet(6.0)

# ---------------- diagonal gusset rib ----------------
# workplane sitting on top of the plate, x along the 45 deg diagonal,
# y vertical (+Z), normal across the rib
rib_plane = cq.Plane(origin=(0, 0, T), xDir=(1, 1, 0), normal=(1, -1, 0))
rib = (
    cq.Workplane(rib_plane)
    .moveTo(RIB_U0, -1.0)          # sunk 1 mm into the plate
    .lineTo(RIB_U0, RIB_H)
    .lineTo(RIB_U1, -1.0)
    .close()
    .extrude(RIB_T / 2.0, both=True)
)

part = plate.union(rib)

# ---------------- countersunk screw holes ----------------
def screw_cutter(x, y):
    thru = (
        cq.Workplane("XY", origin=(x, y, -1.0))
        .circle(HOLE_D / 2.0)
        .extrude(T + 2.0)
    )
    z0 = T - (CSK_D - HOLE_D) / 2.0        # bottom of the countersink
    z1 = T + 1.0                           # top of the cutter
    csk = (
        cq.Workplane("XY", origin=(x, y, z0))
        .circle(HOLE_D / 2.0)
        .workplane(offset=z1 - z0)
        .circle(CSK_D / 2.0 + (z1 - T))
        .loft(ruled=True)
    )
    return thru.union(csk)

for (hx, hy) in [(43, 14), (54, 14), (14, 43), (14, 54)]:
    part = part.cut(screw_cutter(hx, hy))

result = part