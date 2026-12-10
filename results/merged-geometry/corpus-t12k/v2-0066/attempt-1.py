import cadquery as cq

# ---- design parameters (mm) ------------------------------------------------
W       = 40.0      # overall width  (X)  -> 40 mm
H       = 30.0      # overall height (Z)  -> 30 mm tall, cable channels run this way
D       = 14.0      # overall depth  (Y)  = 4 backplate + 8 channel + 2 front wall
BP      = 4.0       # backplate thickness
CH_D    = 8.0       # cable channel diameter
R       = CH_D / 2.0
FRONT   = 2.0       # material in front of each channel
PITCH   = CH_D + 2.0                 # 10 mm -> 2 mm wall between channels
XS      = [-PITCH, 0.0, PITCH]       # channel centres: -10, 0, +10
YC      = BP + R                     # channel axis 8 mm off the wall face
SLOT_W  = 5.0                        # front snap-in opening
NAIL_R  = 1.5                        # 3 mm nail holes
NAIL_X  = 17.0                       # in the 6 mm outer side walls

# ---- base block: backplate + channel body ---------------------------------
part = cq.Workplane("XY").box(W, D, H, centered=(True, False, False))

# ---- cutters ---------------------------------------------------------------
cutters = []
for xc in XS:
    # 8 mm cable channel (runs the full height)
    cutters.append(
        cq.Workplane("XY").center(xc, YC).circle(R).extrude(H + 4, both=True)
    )
    # front snap-in slot: 5 mm wide, from channel axis out through the front face
    cutters.append(
        cq.Workplane("XY")
        .center(xc, YC + 3.5)
        .rect(SLOT_W, 7.0)
        .extrude(H + 4, both=True)
    )

# two 3 mm nail holes through the backplate, centred in the outer walls
for xs in (-NAIL_X, NAIL_X):
    cutters.append(
        cq.Workplane("XZ", origin=(0, D + 2, 0))
        .center(xs, H / 2.0)
        .circle(NAIL_R)
        .extrude(D + 6)
    )

for c in cutters:
    part = part.cut(c)

result = part