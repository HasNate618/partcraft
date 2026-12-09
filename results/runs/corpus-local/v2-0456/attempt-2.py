import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 480.0, 200.0, 75.0   # envelope
TOP_T   = 6.0                  # top plate thickness
WALL    = 5.0                  # side/front/back wall thickness
R_TOP   = 4.0                  # radius on the top edges
R_VERT  = WALL                 # vertical corner radius -> keeps wall exactly 5 mm
POCK_Z  = H - TOP_T            # 69  (underside of top plate)
IN_X    = W / 2.0 - WALL       # 235 (inner face of side walls)
IN_Y    = D / 2.0 - WALL       # 95  (inner face of front/back walls)

RIB_X   = [-160.0, 0.0, 160.0] # three stiffening ribs
RIB_W   = 50.0
RIB_H   = 60.0                 # rib height from the bottom face

POST    = 30.0                 # solid corner posts (carry the rubber pads)
PAD_D   = 10.0                 # rubber pad recess diameter
PAD_DEP = 3.0                  # rubber pad recess depth

HOLE_D  = 50.0                 # rear cable hole
HOLE_X  = 80.0                 # centred in the clear bay between ribs at 0 and 160
HOLE_Z  = 37.5


def block(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))


# ---------------- outer shell ----------------
shell = (cq.Workplane("XY")
         .rect(W, D)
         .extrude(H)
         .edges("|Z").fillet(R_VERT))          # rounded vertical corners
shell = shell.faces(">Z").edges().fillet(R_TOP)  # 4 mm rounded top edges

# ---------------- hollow underside (opens between the three ribs) ----------
bounds = [-IN_X]
for x in RIB_X:
    bounds += [x - RIB_W / 2.0, x + RIB_W / 2.0]
bounds.append(IN_X)

for i in range(0, len(bounds), 2):
    x0, x1 = bounds[i], bounds[i + 1]
    shell = shell.cut(block(x0, x1, -IN_Y, IN_Y, -1.0, POCK_Z))

# ribs are the material left between the bays; trim them to exactly 60 mm tall
# (attached to the underside of the top plate -> z = 9 ... 69, 9 mm ground clearance)
for x in RIB_X:
    shell = shell.cut(block(x - RIB_W / 2.0, x + RIB_W / 2.0,
                            -IN_Y, IN_Y, -1.0, POCK_Z - RIB_H))

# ---------------- corner posts for the rubber pads ----------------
post_centres = []
for sx in (-1, 1):
    for sy in (-1, 1):
        ax = sorted([sx * (IN_X - POST), sx * IN_X])
        ay = sorted([sy * (IN_Y - POST), sy * IN_Y])
        shell = shell.union(block(ax[0], ax[1], ay[0], ay[1], 0.0, POCK_Z))
        post_centres.append(((ax[0] + ax[1]) / 2.0, (ay[0] + ay[1]) / 2.0))

# ---------------- rubber pad recesses (10 mm dia) at each corner ----------
for (px, py) in post_centres:
    shell = shell.cut(cq.Workplane("XY").workplane(offset=-1.0)
                      .center(px, py).circle(PAD_D / 2.0).extrude(PAD_DEP + 1.0))

# ---------------- rear cable hole ----------------
hole = (cq.Workplane(cq.Plane(origin=(HOLE_X, -D / 2.0 - 10.0, HOLE_Z),
                              xDir=(1, 0, 0), normal=(0, 1, 0)))
        .circle(HOLE_D / 2.0)
        .extrude(40.0))
shell = shell.cut(hole)

result = shell