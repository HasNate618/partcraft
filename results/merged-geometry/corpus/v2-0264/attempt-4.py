import cadquery as cq

# ---------------- parameters (mm) ----------------
L       = 300.0   # overall length (X)
W       = 70.0    # overall width, front to back (Y)
H       = 70.0    # box depth (Z)
WALL    = 3.0     # front / side wall thickness
FLOOR   = 3.0     # floor thickness
BACK_T  = 6.0     # back wall + hanging plate thickness
PLATE_H = 30.0    # plate height above the rim
R_OUT   = 8.0     # outer vertical corner radius
R_IN    = R_OUT - WALL
NOTCH_W = 22.0    # hook notch width (clears a 20 mm rail)
NOTCH_D = 12.0    # hook notch depth from top of plate
DRAIN_D = 5.0
DRAIN_X = (-100.0, 0.0, 100.0)

y_back_out = -W / 2.0                          # -35
y_back_in  = y_back_out + BACK_T               # -29
y_front_in =  W / 2.0 - WALL                   #  32
cav_cy     = (y_back_in + y_front_in) / 2.0    #  1.5
TOP        = H + PLATE_H                       # 100

# blank: rounded rectangular block, full height
outer_sk = cq.Sketch().rect(L, W).vertices().fillet(R_OUT)
part = cq.Workplane("XY").placeSketch(outer_sk).extrude(TOP)

# remove everything above the rim except the back 6 mm -> hanging back plate
front_cut = (
    cq.Workplane("XY")
    .box(L + 20, 80, PLATE_H + 10, centered=False)
    .translate((-L / 2 - 10, y_back_in, H))
)
part = part.cut(front_cut)

# hollow out the trough (3 mm walls, 3 mm floor)
cav_sk = cq.Sketch().rect(L - 2 * WALL, y_front_in - y_back_in).vertices().fillet(R_IN)
cavity = (
    cq.Workplane("XY", origin=(0, cav_cy, FLOOR))
    .placeSketch(cav_sk)
    .extrude(H + 10)
)
part = part.cut(cavity)

# hook notch in the top of the back plate (2 mm radii at the loaded corners)
nx, nf, ntop = NOTCH_W / 2.0, 2.0, 40.0
notch = (
    cq.Workplane("XZ", origin=(0, y_back_in + 20.0, TOP - NOTCH_D))
    .moveTo(-nx, ntop)
    .lineTo(-nx, nf)
    .threePointArc((-nx + nf - nf * 0.7071, nf - nf * 0.7071), (-nx + nf, 0))
    .lineTo(nx - nf, 0)
    .threePointArc((nx - nf + nf * 0.7071, nf - nf * 0.7071), (nx, nf))
    .lineTo(nx, ntop)
    .close()
    .extrude(30.0)
)
part = part.cut(notch)

# three 5 mm drain holes through the floor
for x in DRAIN_X:
    part = part.cut(
        cq.Workplane("XY", origin=(x, cav_cy, -1.0))
        .circle(DRAIN_D / 2)
        .extrude(FLOOR + 2)
    )

result = part