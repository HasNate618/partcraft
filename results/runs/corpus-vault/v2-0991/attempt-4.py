import cadquery as cq

# ---------------- parameters (mm) ----------------
OD = 25.0                 # flange outside diameter
WIDTH = 12.0              # overall width
GROOVE_DEPTH = 2.0        # U-groove depth
BORE_D = 4.0              # shaft bore
FLANGE_W = 3.0            # axial width of each flange
GROOVE_R = 1.5            # U-groove bottom radius
RIM_R = 0.5               # outer rim round
CHAM = 0.5                # bore end chamfer

R_OUT = OD / 2.0                       # 12.5
R_GROOVE = R_OUT - GROOVE_DEPTH        # 10.5
R_BORE = BORE_D / 2.0                  # 2.0
Z_G0 = FLANGE_W                        # 3.0
Z_G1 = WIDTH - FLANGE_W                # 9.0


def find_edges(shape, radius, z0, z1=None, tol=1e-6):
    """Full circular edges of `shape` with given radius at axial position z0."""
    if z1 is None:
        z1 = z0
    out = []
    for e in shape.Edges():
        if e.geomType() != "CIRCLE":
            continue
        bb = e.BoundingBox()
        if abs(bb.xlen / 2.0 - radius) > tol:
            continue
        if abs(bb.zmin - z0) > tol or abs(bb.zmax - z1) > tol:
            continue
        out.append(e)
    return out


# ---------------- solid of revolution (axis = Z) ----------------
solid = cq.Workplane("XY").circle(R_OUT).extrude(WIDTH).val()

# U-groove: annular cut in the middle -> 3 mm flange left on each face
solid = solid.cut(
    cq.Workplane("XY")
    .workplane(offset=Z_G0)
    .circle(R_GROOVE)
    .extrude(Z_G1 - Z_G0)
    .val()
)

# shaft bore
solid = solid.cut(cq.Workplane("XY").circle(R_BORE).extrude(WIDTH).val())

# round both inside corners of the groove -> U profile
for z in (Z_G0, Z_G1):
    solid = solid.fillet(GROOVE_R, find_edges(solid, R_GROOVE, z))

# round the outer rim edges
for z in (0.0, WIDTH):
    solid = solid.fillet(RIM_R, find_edges(solid, R_OUT, z))

# chamfer both bore ends
for z in (0.0, WIDTH):
    solid = solid.chamfer(CHAM, CHAM, find_edges(solid, R_BORE, z))

result = cq.Workplane("XY").add(solid)