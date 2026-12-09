import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
R_BASE   = 35.0          # round base: 70 mm diameter
H_BASE   = 8.0           # base thickness
H_TOTAL  = 90.0          # overall height
LEAN     = 20.0          # backrest angle from vertical
T        = 6.0           # wall thickness
TH       = T / math.cos(math.radians(LEAN))   # horizontal depth of the leaning plate (6.385)
W_BOT    = 64.0          # backrest width at its foot (fits on the round base)
W_TOP    = 101.2         # backrest width at the top (100.0 after the 2.5 mm top fillet)
Z_PANEL  = 4.0           # panel foot (buried inside the base for a robust union)
RISE     = H_TOTAL - Z_PANEL                  # 86 mm vertical rise
TOP_CY   = RISE * math.tan(math.radians(LEAN))  # 31.30 mm rearward shift of the top
SLOT     = 14.0          # slot for the 12 mm handset
LIP_T    = 6.0           # front lip wall
LIP_H    = 10.0          # front lip height above the base
LIP_W    = 52.0
CABLE    = 8.0           # cable passage

# ---------------- round base ----------------
base = cq.Workplane("XY").circle(R_BASE).extrude(H_BASE)

# ---------------- leaning backrest (loft: 64 mm foot -> 100 mm top) ----------------
panel = (cq.Workplane("XY")
         .workplane(offset=Z_PANEL).rect(W_BOT, TH)
         .workplane(offset=RISE).center(0, TOP_CY).rect(W_TOP, TH)
         .loft(ruled=True))
panel = panel.edges(">Z").fillet(2.5)          # filleted top

# panel front face at the top of the base (base of the slot)
front_z8 = -TH / 2.0 + (4.0 / RISE) * TOP_CY   # = -1.737

# ---------------- front lip ----------------
lip_back   = front_z8 - SLOT                   # -15.737
lip_front  = lip_back - LIP_T                  # -21.737
lip = (cq.Workplane("XY")
       .center(0, (lip_back + lip_front) / 2.0)
       .rect(LIP_W, LIP_T)
       .extrude(H_BASE + LIP_H))               # foot buried in the base
lip = lip.edges(">Z").fillet(2.0)              # filleted top

# ---------------- cable passage ----------------
hole = (cq.Workplane("XY").workplane(offset=-1.0)
        .center(0, front_z8 - SLOT / 2.0 - 0.8)
        .circle(CABLE / 2.0).extrude(H_BASE + 2.0))

# ---------------- combine ----------------
result = base.union(panel).union(lip).cut(hole)