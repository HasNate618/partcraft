import cadquery as cq

# ---------------- parameters ----------------
L, W, H = 244.0, 190.0, 32.0      # overall footprint / height
FLOOR, WALL = 5.0, 5.0            # floor thickness, rim wall thickness
R_OUT = 20.0                      # outer corner radius

# ---------------- shell ----------------
body = cq.Workplane("XY").rect(L, W).extrude(H).edges("|Z").fillet(R_OUT)

pocket = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(L - 2 * WALL, W - 2 * WALL)
    .extrude(H)
    .edges("|Z")
    .fillet(R_OUT - WALL)
)
body = body.cut(pocket)

# ---------------- cup holder ring (keeps a glass from tipping on the couch) ----------------
cx, cy = 74.0, 26.0
ring = (
    cq.Workplane("XY").workplane(offset=FLOOR - 1.0)
    .center(cx, cy).circle(47.0).extrude(17.0)
    .cut(
        cq.Workplane("XY").workplane(offset=FLOOR - 1.5)
        .center(cx, cy).circle(41.0).extrude(20.0)
    )
)
body = body.union(ring)

# ---------------- dip / sauce well ----------------
body = body.cut(
    cq.Workplane("XY").workplane(offset=FLOOR - 3.0)
    .center(-90.0, 55.0).circle(23.0).extrude(4.0)
)

# ---------------- divider rib ----------------
rib = cq.Workplane("XY").box(4.0, W - 6.0, 16.0).translate((-50.0, 0.0, 12.0))
body = body.union(rib)

# ---------------- hand-hold slots in the short ends ----------------
def handle_cutter(xc):
    bar = cq.Workplane("XY").box(20.0, 76.0, 14.0).translate((xc, 0.0, 22.0))
    e1 = cq.Workplane("YZ").center(-38.0, 22.0).circle(7.0).extrude(20.0).translate((xc - 10.0, 0.0, 0.0))
    e2 = cq.Workplane("YZ").center(38.0, 22.0).circle(7.0).extrude(20.0).translate((xc - 10.0, 0.0, 0.0))
    return bar.union(e1).union(e2)

body = body.cut(handle_cutter(140.0)).cut(handle_cutter(-140.0))

# ---------------- soften edges ----------------
body = body.faces(">Z").edges().fillet(2.0)
body = body.faces("<Z").edges().chamfer(1.2)

result = body