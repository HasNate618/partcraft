import cadquery as cq
from math import cos, sin, radians

# ---------------- parameters (mm) ----------------
N_LOBES   = 5       # finger lobes
LOBE_R    = 22.5    # tip radius  -> 45 mm across the lobes
VALLEY_R  = 17.0    # radius at the bottom of the finger flutes
CUT_R     = 9.0     # flute cutter radius
HEIGHT    = 26.0    # overall height
GRIP_H    = 8.0     # straight fluted band height
BORE_D    = 8.2     # shaft bore (nominal 8 mm shaft)
RELIEF_D  = 12.0    # bottom relief pocket (clears a shoulder / fillet)
RELIEF_H  = 3.0
CROSS_D   = 4.3     # M4 clearance cross hole
CROSS_Z   = 6.5     # height of the cross hole
CBORE_D   = 8.5     # socket-head counterbore
CBORE_DEP = 5.0

# ---------------- 1. revolved blank ----------------
knob = (
    cq.Workplane("XY")
    .moveTo(0.0, 0.0)
    .lineTo(LOBE_R - 1.5, 0.0)
    .lineTo(LOBE_R, 1.5)                 # bottom chamfer
    .lineTo(LOBE_R, GRIP_H)              # straight grip band
    .spline(
        [(21.0, 12.0), (17.0, 16.5), (12.0, 22.0), (8.0, 26.0)],
        includeCurrent=True,
    )                                    # domed shoulder
    .lineTo(0.0, HEIGHT)                 # flat crown, solid rim around the bore
    .close()
    .revolve(360, (0, 0), (0, 1))
    .rotate((0, 0, 0), (1, 0, 0), 90)    # stand the knob up on Z
)

# ---------------- 2. finger flutes ----------------
for i in range(N_LOBES):
    a = radians(90.0 + i * 360.0 / N_LOBES)   # valleys at 90/162/234/306/18 deg
    cx = (VALLEY_R + CUT_R) * cos(a)
    cy = (VALLEY_R + CUT_R) * sin(a)
    cutter = cq.Workplane("XY").moveTo(cx, cy).circle(CUT_R).extrude(HEIGHT)
    knob = knob.cut(cutter)

# ---------------- 3. shaft bore with lead-in chamfer ----------------
bore = (
    cq.Workplane("XY")
    .moveTo(0.0, -1.0)
    .lineTo(BORE_D / 2 + 1.2, -1.0)
    .lineTo(BORE_D / 2, 1.2)             # countersink at the entry
    .lineTo(BORE_D / 2, HEIGHT + 1.0)
    .lineTo(0.0, HEIGHT + 1.0)
    .close()
    .revolve(360, (0, 0), (0, 1))
    .rotate((0, 0, 0), (1, 0, 0), 90)
)
knob = knob.cut(bore)

# ---------------- 4. bottom relief pocket ----------------
relief = cq.Workplane("XY").circle(RELIEF_D / 2).extrude(RELIEF_H)
knob = knob.cut(relief)

# ---------------- 5. cross set-screw hole (along +Y, exits a flute valley) ---
cross = (
    cq.Workplane("XY")
    .circle(CROSS_D / 2)
    .extrude(40)
    .rotate((0, 0, 0), (1, 0, 0), -90)
    .translate((0.0, -20.0, CROSS_Z))
)
knob = knob.cut(cross)

cbore = (
    cq.Workplane("XY")
    .circle(CBORE_D / 2)
    .extrude(20)
    .rotate((0, 0, 0), (1, 0, 0), -90)
    .translate((0.0, VALLEY_R - CBORE_DEP, CROSS_Z))
)
knob = knob.cut(cbore)

result = knob