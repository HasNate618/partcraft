import cadquery as cq

# ---- parameters -------------------------------------------------------
R      = 17.0     # arm outer radius  (26 bore + 2 x 4 wall = 34 mm OD)
BORE_R = 13.0     # 26 mm socket bore radius
ARM    = 70.0     # arm length measured from the corner axis
SOCKET = 25.0     # socket depth
FIL    = 5.0      # fillet radius at the junction

# ---- two perpendicular arms, axes intersecting at the origin ----------
horiz = cq.Workplane("YZ").circle(R).extrude(ARM)     # axis +X, x = 0..70
vert  = cq.Workplane("XY").circle(R).extrude(ARM)     # axis +Z, z = 0..70
body  = horiz.union(vert)

# ---- 26 mm bores, 25 mm deep, opening at each free end ----------------
bore_h = cq.Workplane("YZ").workplane(offset=ARM).circle(BORE_R).extrude(-SOCKET)
bore_v = cq.Workplane("XY").workplane(offset=ARM).circle(BORE_R).extrude(-SOCKET)
body   = body.cut(bore_h).cut(bore_v)

# ---- 5 mm fillet on the re-entrant junction edge (line along Y at x=0,z=0)
def at_inner_corner(e):
    c = e.Center()
    return abs(c.x) < 0.05 and abs(c.z) < 0.05 and abs(c.y) <= R + 0.5

inner = [e for e in body.edges().vals() if at_inner_corner(e)]
print("inner junction edges found:", len(inner))
if inner:
    body = body.newObject(inner).fillet(FIL)

result = body