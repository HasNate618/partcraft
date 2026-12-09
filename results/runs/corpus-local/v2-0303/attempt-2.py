import cadquery as cq

# ---------------- dimensions (mm) ----------------
W         = 200.0   # backing board width
H         = 160.0   # backing board height
T         = 8.0     # backing board thickness
R_CORNER  = 12.0    # backing board corner radius

SHELF_W   = 184.0   # shelf width
SHELF_D   = 72.0    # shelf depth (out from the wall)
SHELF_H   = 34.0    # shelf outer height
WALL      = 6.0     # shelf wall thickness
FLOOR     = 6.0     # shelf floor thickness
R_SHELF   = 12.0    # shelf front corner radius

PEG_X     = 62.0    # peg offset from centre
PEG_Z     = 44.0    # peg distance from wall
PEG_R1    = 8.5     # peg base radius
PEG_R2    = 6.0     # peg top radius
PEG_H     = 56.0    # peg height above shelf floor
PEG_TOP   = FLOOR + PEG_H

KH_X      = 70.0    # keyhole offset
KH_Y      = 128.0   # keyhole big-hole centre height
KH_R      = 5.0     # keyhole big-hole radius
KH_SLOT_W = 6.0     # keyhole slot width
KH_BOT    = 100.0   # keyhole slot bottom

# ---------------- backing board ----------------
plate = (cq.Workplane("XY")
         .box(W, H, T, centered=(True, False, False))
         .edges("|Z").fillet(R_CORNER))

# ---------------- shelf (tray) ----------------
shelf = cq.Workplane("XY").box(SHELF_W, SHELF_H, SHELF_D, centered=(True, False, False))
shelf = shelf.edges(cq.selectors.BoxSelector(
            (-SHELF_W/2 - 1, 10, SHELF_D - 2),
            (SHELF_W/2 + 1, SHELF_H - 10, SHELF_D + 2))).fillet(R_SHELF)

pocket = (cq.Workplane("XY")
          .box(SHELF_W - 2*WALL, SHELF_H, SHELF_D - T - WALL, centered=(True, False, False))
          .translate((0, FLOOR, T)))
shelf = shelf.cut(pocket)

# ---------------- key pegs ----------------
def make_peg(x, z):
    cone = cq.Solid.makeCone(PEG_R1, PEG_R2, PEG_H, cq.Vector(x, FLOOR, z), cq.Vector(0, 1, 0))
    wp = cq.Workplane(obj=cone)
    wp = wp.edges(cq.selectors.BoxSelector(
          (x - 10, PEG_TOP - 1, z - 10), (x + 10, PEG_TOP + 1, z + 10))).fillet(3.5)
    return wp

peg1 = make_peg( PEG_X, PEG_Z)
peg2 = make_peg(-PEG_X, PEG_Z)

# ---------------- assemble ----------------
body = plate.union(shelf).union(peg1).union(peg2)

# ---------------- wall mounting keyhole slots ----------------
def keyhole(x):
    hole = (cq.Workplane("XY").workplane(offset=-1).center(x, KH_Y)
            .circle(KH_R).extrude(T + 2))
    slot = (cq.Workplane("XY").workplane(offset=-1)
            .center(x, (KH_Y + KH_BOT)/2)
            .rect(KH_SLOT_W, KH_Y - KH_BOT)
            .extrude(T + 2))
    return hole.union(slot)

body = body.cut(keyhole(KH_X).union(keyhole(-KH_X)))

result = body