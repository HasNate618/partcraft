import cadquery as cq

# ---------------- parameters (mm) ----------------
W       = 300.0    # overall width  (X)
D       = 55.0     # overall depth  (Y)
BACK_T  = 6.0      # back plate thickness
BACK_H  = 100.0    # back plate height
FLOOR_T = 3.0      # shelf floor thickness
LIP_T   = 4.0      # front lip thickness
LIP_H   = 12.0     # front lip height above floor
WALL_T  = 4.0      # side wall thickness
RIM_H   = 12.0     # side wall height above floor
HOLE_D  = 4.5      # screw clearance hole diameter
CSK_D   = 9.0      # countersink head diameter
HOLE_Z  = 78.0     # screw hole height on back plate
HOLE_XS = (-120.0, 0.0, 120.0)


def box(x_len, y_len, z_len, x, y, z):
    """Axis-aligned box whose lower corner sits at (x, y, z)."""
    return (cq.Workplane("XY")
            .box(x_len, y_len, z_len, centered=(True, True, False))
            .translate((x + x_len / 2.0, y + y_len / 2.0, z)))


def cut_shape(part, s):
    """Boolean-subtract a raw solid from a workplane body."""
    return part.cut(cq.Workplane("XY").add(s))


# ---------------- body ----------------
back  = box(W, BACK_T, BACK_H, -W / 2.0, 0.0, 0.0)                    # y 0..6
floor = box(W, D - BACK_T, FLOOR_T, -W / 2.0, BACK_T, 0.0)            # y 6..55, z 0..3
lip   = box(W, LIP_T, LIP_H, -W / 2.0, D - LIP_T, FLOOR_T)            # y 51..55, z 3..15
left  = box(WALL_T, D - BACK_T, RIM_H, -W / 2.0, BACK_T, FLOOR_T)     # x -150..-146
right = box(WALL_T, D - BACK_T, RIM_H, W / 2.0 - WALL_T, BACK_T, FLOOR_T)

part = back.union(floor).union(lip).union(left).union(right)

# ---------------- three countersunk mounting holes ----------------
for x in HOLE_XS:
    thru = cq.Solid.makeCylinder(HOLE_D / 2.0, BACK_T + 8.0,
                                 cq.Vector(x, -4.0, HOLE_Z), cq.Vector(0, 1, 0))
    csk = cq.Solid.makeCone(CSK_D / 2.0, 0.0, CSK_D / 2.0,
                            cq.Vector(x, BACK_T, HOLE_Z), cq.Vector(0, -1, 0))
    part = cut_shape(part, thru)
    part = cut_shape(part, csk)

# ---------------- edge treatment ----------------
part = part.edges("|Z").chamfer(2.0)      # all vertical corners
part = part.faces(">Z").chamfer(1.0)      # top edge of the back plate

result = part