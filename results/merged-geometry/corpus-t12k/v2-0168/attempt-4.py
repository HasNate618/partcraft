import cadquery as cq
from cadquery import selectors

# ---------------- parameters ----------------
OD       = 65.0          # spool outer diameter
R        = OD / 2.0      # 32.5
THK      = 12.0          # spool thickness (spool axis = Z)
GROOVE_W = 5.0           # cable groove width (along the axis)
GROOVE_D = 4.0           # cable groove radial depth
HOLE_D   = 6.0           # centre hole diameter
SLOT_W   = 3.0           # radial slot width, rim -> centre hole
EAR_H    = 8.0           # retaining ear height above the top face
EAR_IN   = 10.0          # ear projection inward from the rim
EAR_W    = 12.0          # ear width (tangential)

# ---------------- spool body ----------------
result = cq.Workplane("XY").cylinder(THK, R)

# ---- retaining ears (built oversized outward, then trimmed to the outline) ----
ear_r_in = R - EAR_IN                     # 22.5 : inboard edge of each ear
for ang in (90.0, 270.0):
    prof = (
        cq.Workplane("XY")
        .workplane(offset=THK / 2.0)
        .center((ear_r_in + R + 2.0) / 2.0, 0)
        .rect(EAR_IN + 2.0, EAR_W)
    )
    # round the two inboard corners of the tab
    prof = prof.vertices(
        selectors.BoxSelector((ear_r_in - 2, -30, -100), (ear_r_in + 2, 30, 100))
    ).fillet(3.0)
    ear = prof.extrude(EAR_H).rotate((0, 0, 0), (0, 0, 1), ang)
    result = result.union(ear)

# trim everything to the 65 mm outline (also squares up the ear ends on the rim)
trim = cq.Workplane("XY").workplane(offset=-(THK / 2.0 + 1.0)).circle(R).extrude(THK + 2 * EAR_H + 4)
result = result.intersect(trim)

# ---- cable groove: 5 mm wide (axial), 4 mm deep (radial), centred on mid-thickness ----
groove = (
    cq.Workplane("XY")
    .circle(R + 1.0)
    .circle(R - GROOVE_D)
    .extrude(GROOVE_W / 2.0, both=True)
)
result = result.cut(groove)

# ---- centre hole ----
result = result.cut(cq.Workplane("XY").circle(HOLE_D / 2.0).extrude(THK, both=True))

# ---- 3 mm slot from the rim to the centre hole (runs into the bore) ----
x_in, x_out = -1.0, R + 6.0
slot = (
    cq.Workplane("XY")
    .center((x_in + x_out) / 2.0, 0)
    .rect(x_out - x_in, SLOT_W)
    .extrude(THK, both=True)
)
result = result.cut(slot)

result = result.clean()