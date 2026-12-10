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

# ---------------- key pegs: flat vertical base, tapering up and out ----------------
def make_hook(x, z0, ang_deg=50.0, length=40.0, r_base=7.5, r_tip=4.5):
    a = math.radians(ang_deg)
    d = cq.Vector(0.0, math.cos(a), math.sin(a))
    face = cq.Vector(x, PLATE_T, z0)
    base_c = cq.Vector(x, PLATE_T - 1.0, z0)      # 1 mm inside the plate for a solid union
    tip_c = face.add(d.multiply(length))

    c1 = cq.Wire.makeCircle(r_base, base_c, cq.Vector(0, 1, 0))
    c2 = cq.Wire.makeCircle(r_tip, tip_c, d)
    peg = cq.Workplane().newObject([cq.Solid.makeLoft([c1, c2])])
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