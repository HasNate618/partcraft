import cadquery as cq
from cadquery.selectors import NearestToPointSelector

# ---------------- parameters (mm) ----------------
BASE_R, BASE_T = 45.0, 4.0      # 90 mm dia base plate, 4 mm thick
H = 60.0                        # overall height
CUP_R = 20.0                    # 40 mm outer cup
CAV_R = 17.0                    # 34 mm cavity  -> 3 mm wall
TOP_R = 12.0                    # 24 mm bore at rim
THROAT_R = 9.8                  # 19.6 mm throat (grips 20 mm handle)
FUNNEL_TOP_Z = 38.0             # top of straight cavity wall
TAPER_BOT_Z = 45.0              # bottom of the 15 mm grip taper (60-15)
BEAD_R = 1.5                    # 3 mm rim bead
SLOT_W = 8.0                    # drainage slot width
SLOT_Z0, SLOT_Z1 = 4.0, 29.0    # slots from base up 25 mm
SLOT_R0, SLOT_R1 = 15.0, 23.0   # radial extent of slot cutter

def fillet_at(wp, pt, r):
    return wp.edges(NearestToPointSelector(pt)).fillet(r)

# ---------------- outer body ----------------
base = cq.Workplane("XY").circle(BASE_R).extrude(BASE_T)
cup = cq.Workplane("XY").circle(CUP_R).extrude(H)
bead = (cq.Workplane("XZ").moveTo(CUP_R, H - BEAD_R).circle(BEAD_R)
        .revolve(360, (0, 0), (0, 1)))
part = base.union(cup).union(bead)

# ---------------- outer edge fillets ----------------
part = fillet_at(part, (BASE_R, 0, 0), 1.2)                 # bottom rim
part = fillet_at(part, (BASE_R, 0, BASE_T), 1.2)            # base top rim
part = fillet_at(part, (CUP_R, 0, BASE_T), 2.0)             # cup / plate fillet
part = fillet_at(part, (CUP_R, 0, H - 2 * BEAD_R), 0.7)     # crease under bead

# ---------------- inner cavity ----------------
cav = (cq.Workplane("XZ")
       .moveTo(0, BASE_T)
       .lineTo(CAV_R, BASE_T)
       .lineTo(CAV_R, FUNNEL_TOP_Z)
       .lineTo(THROAT_R, TAPER_BOT_Z)
       .lineTo(TOP_R, H)
       .lineTo(TOP_R, H + 2)
       .lineTo(0, H + 2)
       .close()
       .revolve(360, (0, 0), (0, 1)))
part = part.cut(cav)

# ---------------- inner edge fillets ----------------
part = fillet_at(part, (CAV_R, 0, BASE_T), 1.5)             # cavity floor
part = fillet_at(part, (CAV_R, 0, FUNNEL_TOP_Z), 1.0)       # funnel top
part = fillet_at(part, (THROAT_R, 0, TAPER_BOT_Z), 1.0)     # throat
part = fillet_at(part, (TOP_R, 0, H), 1.0)                  # bore rim

# ---------------- four drainage slots ----------------
slot = (cq.Workplane("XY")
        .box(SLOT_W, SLOT_R1 - SLOT_R0, SLOT_Z1 - SLOT_Z0,
             centered=(True, True, False))
        .translate((0, (SLOT_R0 + SLOT_R1) / 2, SLOT_Z0))
        .edges().fillet(1.0))
for i in range(4):
    part = part.cut(slot.rotate((0, 0, 0), (0, 0, 1), 90 * i))

result = part