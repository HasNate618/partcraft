import cadquery as cq

# ---------------------------------------------------------------- dimensions (mm)
PLATE_W, PLATE_H, PLATE_T = 170.0, 70.0, 7.0
CORNER_R, FACE_FILLET = 12.0, 2.0

SCREW_D, CBORE_D, CBORE_DEPTH = 4.5, 9.0, 3.5
SCREW_PTS = [(-68.0, 20.0), (68.0, 20.0), (-68.0, -20.0), (68.0, -20.0)]

PEG_XS = [-54.0, -18.0, 18.0, 54.0]
PEG_R, LIP_R = 5.0, 7.0
SHANK_L, LIP_L, TIP_L = 20.0, 5.0, 2.0
TILT = 15.0
EMBED = 3.0

# ---------------------------------------------------------------- back plate (lies on the bed, back face down)
plate = cq.Workplane("XY").rect(PLATE_W, PLATE_H).extrude(PLATE_T).edges("|Z").fillet(CORNER_R)
plate = plate.faces(">Z").edges().fillet(FACE_FILLET)

# mounting holes: through hole + counterbore sunk into the front face
plate = plate.cut(
    cq.Workplane("XY").workplane(offset=-1.0)
    .pushPoints(SCREW_PTS).circle(SCREW_D / 2.0).extrude(PLATE_T + 3.0)
)
plate = plate.cut(
    cq.Workplane("XY").workplane(offset=PLATE_T - CBORE_DEPTH)
    .pushPoints(SCREW_PTS).circle(CBORE_D / 2.0).extrude(CBORE_DEPTH + 2.0)
)

# ---------------------------------------------------------------- hook pegs (revolved, tilted up 15 deg)
def peg():
    total = SHANK_L + LIP_L + TIP_L
    w = (
        cq.Workplane("XZ")
        .moveTo(0.0, -EMBED)
        .lineTo(PEG_R, -EMBED)
        .lineTo(PEG_R, SHANK_L)
        .lineTo(LIP_R, SHANK_L + LIP_L)
        .lineTo(LIP_R, total)
        .lineTo(0.0, total)
        .close()
        .revolve(360.0, (0, 0, 0), (0, 1, 0))
    )
    return w.edges(">Z").fillet(1.5)

result = plate
for x in PEG_XS:
    p = peg().rotate((0, 0, 0), (1, 0, 0), -TILT).translate((x, 0, PLATE_T))
    result = result.union(p)