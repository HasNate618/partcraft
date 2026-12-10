import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 480.0, 200.0, 75.0      # overall width, depth, height
TOP_T = 6.0                        # top plate thickness
WALL = 5.0                         # perimeter wall thickness
TOP_R = 4.0                        # radius on the top edges
RIB_W = 50.0                       # stiffening rib width (X)
RIB_H = 60.0                       # stiffening rib height (Z)
CAV_R = 50.0                       # internal corner radius of the cavity
CABLE_D = 50.0                     # rear cable hole diameter
CABLE_Z = 35.0                     # cable hole centre height
CHANNEL = 30.0                     # clear cable channel along the rear
PAD_D = 10.0                       # rubber pad recess diameter
PAD_DEPTH = 3.0                    # rubber pad recess depth
PAD_INSET = 13.0                   # pad centre inset from each edge

# ---------------- 1. solid block with rounded top edges ----------------
riser = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))
riser = riser.faces(">Z").edges().fillet(TOP_R)

# ---------------- 2. hollow underside (5 mm walls, 6 mm top) ----------------
cav_w, cav_d = W - 2 * WALL, D - 2 * WALL
cav_h = H - TOP_T + 1.0


def slab(w, d):
    return (
        cq.Workplane("XY")
        .box(w, d, cav_h, centered=(True, True, False))
        .translate((0, 0, -1.0))
    )


# rounded rectangle = two crossed slabs + four corner discs (Minkowski sum)
cavity = slab(cav_w - 2 * CAV_R, cav_d).union(slab(cav_w, cav_d - 2 * CAV_R))
for sx in (-1, 1):
    for sy in (-1, 1):
        corner = (
            cq.Workplane("XY")
            .center(sx * (cav_w / 2 - CAV_R), sy * (cav_d / 2 - CAV_R))
            .circle(CAV_R)
            .extrude(cav_h)
            .translate((0, 0, -1.0))
        )
        cavity = cavity.union(corner)
riser = riser.cut(cavity)

# ---------------- 3. three 50 mm wide, 60 mm tall stiffening ribs ----------------
rib_len = D - 2 * WALL - CHANNEL          # 160 mm, leaves a rear cable channel
rib_y = -(D / 2 - WALL) + rib_len / 2     # centre of the rib run
for xc in (-130.0, 0.0, 130.0):           # even 80 mm bays between the ribs
    rib = (
        cq.Workplane("XY")
        .center(xc, rib_y)
        .rect(RIB_W, rib_len)
        .extrude(RIB_H + 1.0)
        .translate((0, 0, H - TOP_T - RIB_H))
    )
    riser = riser.union(rib)

# ---------------- 4. 50 mm diameter rear cable hole ----------------
cable = (
    cq.Workplane("XZ")
    .center(0, CABLE_Z)
    .circle(CABLE_D / 2)
    .extrude(20.0)
    .translate((0, 105.0, 0))
)
riser = riser.cut(cable)

# ---------------- 5. 10 mm rubber pad recesses at each corner ----------------
for sx in (-1, 1):
    for sy in (-1, 1):
        pad = (
            cq.Workplane("XY")
            .center(sx * (W / 2 - PAD_INSET), sy * (D / 2 - PAD_INSET))
            .circle(PAD_D / 2)
            .extrude(PAD_DEPTH + 1.0)
            .translate((0, 0, -1.0))
        )
        riser = riser.cut(pad)

result = riser