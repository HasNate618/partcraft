import cadquery as cq

# ---------------- parameters (mm) ----------------
R_OUT, RIM_W, RIM_H = 50.0, 9.0, 11.0     # wheel OD 100, rim section 9 x 11
RIM_ROF, RIM_RIF, RIM_CH = 3.5, 2.5, 1.5  # rim round-overs / bottom chamfer
HUB_D, HUB_H = 32.0, 26.0                 # hub
HUB_TOP_R, HUB_BOT_C = 2.0, 1.0
SPK_N, SPK_W, SPK_H, SPK_R, SPK_Z = 5, 7.0, 8.0, 2.5, 1.5
SPK_END = R_OUT - 2.0                     # spokes buried in the rim
SQ_AF, SQ_DEPTH, SQ_LEAD = 10.0, 18.0, 1.2  # stem socket (3/8" square + clearance)
SET_D, SET_Z = 5.0, 9.0                   # M6 grub-screw tap-drill hole
TOP_D = 5.5                               # M5 retaining-screw clearance

RI = R_OUT - RIM_W
K = 0.29289  # 1 - cos45

# ---------------- rim: revolved rounded cross-section ----------------
rim = (
    cq.Workplane("XZ")
    .moveTo(RI, 0)
    .lineTo(R_OUT - RIM_CH, 0)
    .lineTo(R_OUT, RIM_CH)
    .lineTo(R_OUT, RIM_H - RIM_ROF)
    .threePointArc((R_OUT - RIM_ROF * K, RIM_H - RIM_ROF * K),
                   (R_OUT - RIM_ROF, RIM_H))
    .lineTo(RI + RIM_RIF, RIM_H)
    .threePointArc((RI + RIM_RIF * K, RIM_H - RIM_RIF * K),
                   (RI, RIM_H - RIM_RIF))
    .close()
    .revolve(360.0, (0, 0, 0), (0, 0, 1))
)

# ---------------- spokes ----------------
spoke = (
    cq.Workplane("XY")
    .box(SPK_END, SPK_W, SPK_H)
    .translate((SPK_END / 2.0, 0, SPK_Z + SPK_H / 2.0))
    .edges("|X")
    .fillet(SPK_R)
)

wheel = rim
for i in range(SPK_N):
    wheel = wheel.union(spoke.rotate((0, 0, 0), (0, 0, 1), i * 360.0 / SPK_N))

# ---------------- hub ----------------
hub = (
    cq.Workplane("XY")
    .circle(HUB_D / 2.0)
    .extrude(HUB_H)
    .edges(">Z")
    .fillet(HUB_TOP_R)
    .edges("<Z")
    .chamfer(HUB_BOT_C)
)
wheel = wheel.union(hub)

# ---------------- square stem socket, opening downwards ----------------
socket = (
    cq.Workplane("XY")
    .rect(SQ_AF, SQ_AF)
    .extrude(SQ_DEPTH + 1.0)
    .translate((0, 0, -1.0))
)
wheel = wheel.cut(socket)

# lead-in chamfer at the socket mouth
mouth = wheel.edges(
    cq.selectors.BoxSelector((-SQ_AF, -SQ_AF, -0.6), (SQ_AF, SQ_AF, 0.6))
)
wheel = mouth.chamfer(SQ_LEAD)

# ---------------- retaining screw clearance hole ----------------
wheel = wheel.cut(
    cq.Workplane("XY").circle(TOP_D / 2.0).extrude(HUB_H + 2.0)
)

# ---------------- radial set-screw hole (M6 tap drill) ----------------
wheel = wheel.cut(
    cq.Workplane("XY")
    .circle(SET_D / 2.0)
    .extrude(HUB_D / 2.0 + 2.0)
    .rotate((0, 0, 0), (0, 1, 0), 90.0)
    .translate((0, 0, SET_Z))
)

result = wheel