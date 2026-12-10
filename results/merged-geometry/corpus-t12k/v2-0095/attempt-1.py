import cadquery as cq

# ---------------- parameters (mm)
BASE_L, BASE_W, BASE_T = 34.0, 18.0, 3.0
CORNER_R = 5.0
SCREW_X, SCREW_D, CSK_D = 12.0, 3.4, 6.6
TAPE_L, TAPE_W, TAPE_DEPTH, TAPE_R = 28.0, 12.0, 0.5, 3.0

WALL = 0.9          # bellows wall thickness
RMAX, RMIN = 7.2, 5.0
SEG_H = 1.6         # height of one half-corrugation
N_CORR = 2
PAD_R, PAD_T, PAD_FILLET = 7.4, 2.4, 1.5
VENT_D = 1.8

Z_BELL_TOP = BASE_T + 2 * N_CORR * SEG_H      # 9.4
Z_TOP = Z_BELL_TOP + PAD_T                    # 11.8

# ---------------- base plate
base = (cq.Workplane("XY")
        .box(BASE_L, BASE_W, BASE_T, centered=(True, True, False))
        .edges("|Z").fillet(CORNER_R))

# adhesive tape recess in the mounting face
tape_cut = (cq.Workplane("XY")
            .box(TAPE_L, TAPE_W, TAPE_DEPTH + 0.2, centered=(True, True, False))
            .edges("|Z").fillet(TAPE_R)
            .translate((0, 0, -0.1)))
base = base.cut(tape_cut)

# countersunk screw holes from the front face
base = (base.faces(">Z").workplane()
        .pushPoints([(-SCREW_X, 0), (SCREW_X, 0)])
        .cskHole(SCREW_D, CSK_D, 90))

# ---------------- zig-zag bellows spring (solid of revolution)
outer_pts = [(RMAX, BASE_T)]
for i in range(N_CORR):
    outer_pts.append((RMIN, BASE_T + (2 * i + 1) * SEG_H))
    outer_pts.append((RMAX, BASE_T + (2 * i + 2) * SEG_H))
inner_pts = [(r - WALL, z) for (r, z) in outer_pts]


def rev_profile(pts):
    """Revolve a closed profile (r,z) about the global Z axis built on XZ plane."""
    w = cq.Workplane("XZ").polyline(pts).close()
    return w.revolve(360, (0, 0, 0), (0, 1, 0))


outer_solid = rev_profile(outer_pts)
inner_solid = rev_profile(inner_pts)
bellows = outer_solid.cut(inner_solid)

# ---------------- bumper pad
pad = (cq.Workplane("XY")
       .workplane(offset=Z_BELL_TOP)
       .circle(PAD_R)
       .extrude(PAD_T)
       .faces(">Z").edges().fillet(PAD_FILLET))

part = base.union(bellows).union(pad)

# air bleed hole -> pneumatic damping + no sealed void
part = part.cut(cq.Workplane("XY").workplane(offset=Z_BELL_TOP - 1.0)
                .circle(VENT_D / 2).extrude(PAD_T + 2.0))

result = part.clean()