import cadquery as cq

# ---------------- parameters (mm)
R_OUT, R_IN = 30.0, 21.0      # rim: 60 dia, 9 mm radial width
RIM_T = 4.0                   # rim thickness
HUB_R, HUB_L = 9.0, 16.0      # hub 18 dia x 16 long
BORE_D = 5.1                  # shaft bore
SPOKE_T = 4.5                 # spoke thickness
PIN_D = 4.0                   # hinge pin hole
PIN_X, PIN_Z = 25.5, 9.0      # hinge pin centre
HANDLE_LEN = 20.0             # pivot to tip
HANDLE_W = 4.7                # handle width (slot 4.5 -> slight overlap)

# ---------------- rim
rim = (cq.Workplane("XY").circle(R_OUT).circle(R_IN)
       .extrude(RIM_T).translate((0, 0, -RIM_T / 2)))

# ---------------- hub
hub = (cq.Workplane("XY").circle(HUB_R).extrude(HUB_L)
       .translate((0, 0, -HUB_L / 2)))

# ---------------- three spokes, 4.5 x 4.5, 120 deg apart
spk = (cq.Workplane("XY").box(R_IN + 4, SPOKE_T, SPOKE_T)
       .translate(((R_IN + 4) / 2 - 2, 0, 0)))
spokes = spk
for a in (120, 240):
    spokes = spokes.union(spk.rotate((0, 0, 0), (0, 0, 1), a))

# ---------------- crank pad on the rim (at 0 deg, on +Z face)
pad = cq.Workplane("XY").box(8.0, 9.5, 5.5).translate((PIN_X, 0, 2.75))

# ---------------- clevis ears (2.5 thick each, 4.5 mm slot)
def ear_profile():
    return (cq.Workplane("XZ")
            .moveTo(21.5, 5.0).lineTo(29.5, 5.0).lineTo(29.5, 9.0)
            .threePointArc((25.5, 13.0), (21.5, 9.0)).close())

ear_pos = ear_profile().extrude(2.5, both=True).translate((0, 3.5, 0))
ear_neg = ear_profile().extrude(2.5, both=True).translate((0, -3.5, 0))

# ---------------- folding handle: rounded pivot end + 20 mm arm + grip
handle_profile = (cq.Workplane("XZ")
                  .moveTo(21.5, 9.0).lineTo(21.5, 25.0)
                  .threePointArc((25.5, 29.0), (29.5, 25.0))
                  .lineTo(29.5, 9.0)
                  .threePointArc((25.5, 5.0), (21.5, 9.0)).close())
handle = handle_profile.extrude(HANDLE_W, both=True)

# ---------------- union
part = (rim.union(hub).union(spokes).union(pad)
        .union(ear_pos).union(ear_neg).union(handle))

# ---------------- 5.1 mm shaft bore
part = part.cut(cq.Workplane("XY").circle(BORE_D / 2)
                .extrude(HUB_L + 6).translate((0, 0, -(HUB_L + 6) / 2)))

# ---------------- 4 mm hinge pin hole
part = part.cut(cq.Workplane("XZ").center(PIN_X, PIN_Z)
                .circle(PIN_D / 2).extrude(24, both=True))

result = part