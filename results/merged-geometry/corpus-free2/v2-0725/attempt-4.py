import cadquery as cq

# ---------------- parameters (mm) ----------------
BASE_L, BASE_W, BASE_T = 25.0, 12.0, 2.0     # desk base plate
CH_LEN  = 16.0                                # length of the C-cradle along X
CH_OD, CH_ID, WALL = 9.0, 6.0, 1.5            # bore 6 for a 5 mm cable, 1.5 walls
CH_Z   = BASE_T + WALL + CH_ID / 2.0          # 6.5  channel axis height
SLOT_W = 4.6                                  # snap opening at the top
X0     = -BASE_L / 2.0                        # channel start (-12.5)
PAD_D, PAD_H, PAD_X = 9.0, 4.0, 7.5           # 4 mm tall mounting pad
HOLE_D, CSK_D = 3.0, 6.0                      # M3 countersunk

# ---------------- base plate (z 0..2) ----------------
base = cq.Workplane("XY").box(BASE_L, BASE_W, BASE_T).translate((0, 0, BASE_T / 2))

# ---------------- channel body: straight-sided U + round arch ----------------
body = (cq.Workplane("XY").box(CH_LEN, CH_OD, CH_Z - 1.0)
        .translate((X0 + CH_LEN / 2, 0, 1.0 + (CH_Z - 1.0) / 2)))

arch = (cq.Workplane("YZ", origin=(X0, 0, 0))
        .center(0, CH_Z).circle(CH_OD / 2).extrude(CH_LEN))

bore = (cq.Workplane("YZ", origin=(X0 - 1, 0, 0))
        .center(0, CH_Z).circle(CH_ID / 2).extrude(CH_LEN + 2))

slot = (cq.Workplane("XY").box(CH_LEN + 2, SLOT_W, 7.5)
        .translate((X0 + CH_LEN / 2, 0, 5.0 + 7.5 / 2)))

channel = body.union(arch).cut(bore).cut(slot)

# blunt the four snap-arm tip edges (slot walls meeting bore / outer arch)
channel = channel.edges(cq.selectors.BoxSelector((-12.4, -2.6, 8.2),
                                                 (3.4, 2.6, 10.6))).fillet(0.6)

# ---------------- mounting pad ----------------
pad = cq.Workplane("XY").circle(PAD_D / 2).extrude(PAD_H).translate((PAD_X, 0, 0))

# ---------------- assemble ----------------
result = base.union(channel).union(pad)

# 3 mm through hole with 90 deg countersink, drilled through pad AND base
result = (result.faces(cq.selectors.NearestToPointSelector((PAD_X, 0, PAD_H)))
          .workplane().cskHole(HOLE_D, CSK_D, 90))