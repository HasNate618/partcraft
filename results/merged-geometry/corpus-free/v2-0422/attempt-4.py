import cadquery as cq

# ---------------------------------------------------------------- parameters
W = 100.0                  # overall width (X)
PROF = [                   # side profile in (Y depth from wall, Z up)
    (0, 0),                # A back-bottom
    (52, 0),               # B front-bottom
    (52, 30),              # C top of front lip
    (46, 30),              # D inner top of lip
    (46, 12),              # E shelf top / lip inner base
    (36, 12),              # F back of phone seat, start of 15 deg recline
    (6, 118),              # G recline meets wall plate
    (0, 118),              # H back-top
]

# ---------------------------------------------------------------- main body
body = (
    cq.Workplane("YZ")
    .polyline(PROF)
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0, 0))
)

# ------------------------------------------------- hollow out behind recline
void_prof = [(6, 12), (6, 81.3), (25.61, 12), (25.61, -2), (6, -2)]
void = (
    cq.Workplane("YZ")
    .polyline(void_prof)
    .close()
    .extrude(88.0)
    .translate((-44.0, 0, 0))
)
res = body.cut(void)


# ---------------------------------------------------------------- helpers
def cyl_y(r, h, xc, y0, zc):
    """cylinder of radius r, from y=y0 to y0+h, axis along +Y, at (xc,zc)"""
    c = cq.Workplane("XY").circle(r).extrude(h).rotate((0, 0, 0), (1, 0, 0), -90)
    return c.translate((xc, y0, zc))


def box_at(dx, dy, dz, xc, yc, zc):
    return cq.Workplane("XY").box(dx, dy, dz).translate((xc, yc, zc))


# --------------------------------------------------------- drainage slots
for x in (-25.0, 0.0, 25.0):
    res = res.cut(box_at(10.0, 8.0, 20.0, x, 40.5, 6.0))

# ------------------------------------------------- side guides for the phone
for x in (-45.0, 45.0):
    res = res.union(box_at(4.0, 19.0, 11.0, x, 42.5, 17.5))

# ------------------------------------------------------- hanging keyholes
zs = 90.0
for xc in (-30.0, 30.0):
    # pocket in the back face for the screw head (11 wide x 2.6 deep)
    res = res.cut(box_at(11.0, 2.7, 26.0, xc, 1.25, zs + 7.5))
    # narrow slot for the shank, through the remaining plate
    res = res.cut(box_at(5.2, 6.2, 20.0, xc, 3.0, zs + 10.0))

# ------------------------------------------------------------- softening
edges = []
for sel in (">X", "<X"):
    for e in res.faces(sel).edges().vals():
        if abs(e.Center().z) < 0.5:
            continue
        edges.append(e)
res = res.newObject(edges).fillet(2.0)

result = res