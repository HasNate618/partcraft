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
EMBED = 0.6         # overlap into base plate to guarantee fusion
PAD_OVERLAP = 0.5   # overlap of pad onto bellows top ring

z0 = BASE_T - EMBED
outer_pts = [(RMAX, z0)]
for i in range(N_CORR):
    outer_pts.append((RMIN, z0 + (2 * i + 1) * SEG_H))
    outer_pts.append((RMAX, z0 + (2 * i + 2) * SEG_H))
inner_pts = [(r - WALL, z) for (r, z) in outer_pts]

Z_BELL_TOP = outer_pts[-1][1]                 # 8.8
Z_PAD_BOT = Z_BELL_TOP - PAD_OVERLAP          # 8.3
Z_TOP = Z_PAD_BOT + PAD_T                     # 10.7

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


# ---------------- zig-zag bellows spring (solid of revolution about Z)
def rev_profile(pts):
    """Revolve a closed (r,z) profile: sketched in XY about Y, then stood up on Z."""
    w = cq.Workplane("XY").polyline(pts).close()
    s = w.revolve(360, (0, 0, 0), (0, 1, 0))
    return s.rotate((0, 0, 0), (1, 0, 0), 90)


bellows = rev_profile(outer_pts).cut(rev_profile(inner_pts))

# ---------------- bumper pad (overhangs the bellows top ring)
pad = (cq.Workplane("XY")
       .workplane(offset=Z_PAD_BOT)
       .circle(PAD_R)
       .extrude(PAD_T)
       .faces(">Z").edges().fillet(PAD_FILLET))

part = base.union(bellows).union(pad)

# air bleed hole -> pneumatic damping, and no sealed internal void
part = part.cut(cq.Workplane("XY").workplane(offset=BASE_T + 0.5)
                .circle(VENT_D / 2).extrude(PAD_T + 4.0))

result = part.clean()