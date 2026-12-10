import cadquery as cq
import math

# ---------------- main dimensions (mm) ----------------
W        = 170.0          # overall width
PLATE_T  = 5.0            # back plate thickness
PLATE_H  = 215.0          # overall height
TRAY_D   = 62.0           # tray depth out from wall
TRAY_H   = 30.0           # tray overall height
WALL     = 5.0            # tray wall thickness
FLOOR    = 5.0            # tray floor thickness

# ---------------- back plate (rounded top corners) ----------------
plate = (
    cq.Workplane("XY")
    .box(W, PLATE_T, PLATE_H, centered=(True, False, False))
    .edges("|Y")
    .edges(">Z")
    .fillet(15.0)
)

# ---------------- tray ----------------
tray = cq.Workplane("XY").box(W, TRAY_D, TRAY_H, centered=(True, False, False))
pocket = (
    cq.Workplane("XY")
    .box(W - 2 * WALL, TRAY_D - PLATE_T - WALL, 3 * TRAY_H, centered=(True, False, False))
    .translate((0, PLATE_T, FLOOR))
)
tray = tray.cut(pocket)

body = plate.union(tray)

# ---------------- key pegs (angled up so rings slide back to the wall) ----------------
def make_hook(x, z0, ang_deg=50.0, length=40.0, r_base=7.5, r_tip=4.5):
    a = math.radians(ang_deg)
    d = cq.Vector(0.0, math.cos(a), math.sin(a))
    face = cq.Vector(x, PLATE_T, z0)
    tip_c = face.add(d.multiply(length))

    # flat, vertical base 1 mm inside the plate -> no protrusion behind the wall face
    p1 = cq.Plane(origin=(x, PLATE_T - 1.0, z0), xDir=(1, 0, 0), normal=(0, 1, 0))
    p2 = cq.Plane(origin=tip_c, xDir=(1, 0, 0), normal=d)
    w1 = cq.Workplane(p1).circle(r_base)
    w2 = cq.Workplane(p2).circle(r_tip)
    peg = cq.Workplane().add(w1.val()).add(w2.val()).loft()
    tip = cq.Workplane(cq.Plane(origin=tip_c)).sphere(r_tip)
    return peg.union(tip)

body = body.union(make_hook(-45.0, 140.0)).union(make_hook(45.0, 140.0))

# ---------------- keyhole mounts ----------------
def keyhole(x, z_big, slot_len=15.0, r_big=4.6, r_small=2.3):
    def cyl_y(r, zc):
        return (
            cq.Workplane(cq.Plane(origin=(x, -8.0, zc), xDir=(1, 0, 0), normal=(0, 1, 0)))
            .circle(r)
            .extrude(26.0)
        )
    z_low = z_big - slot_len
    slot = (
        cq.Workplane("XY")
        .box(2 * r_small, 26.0, slot_len, centered=(True, False, False))
        .translate((x, -8.0, z_low))
    )
    return cyl_y(r_big, z_big).union(slot).union(cyl_y(r_small, z_low))

body = body.cut(keyhole(-50.0, 180.0)).cut(keyhole(50.0, 180.0))

result = body