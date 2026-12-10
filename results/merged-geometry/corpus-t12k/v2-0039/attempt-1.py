import cadquery as cq

# ---------- parameters (mm) ----------
L, W = 100.0, 64.0        # overall footprint of the deck
CR = 12.0                 # deck corner radius
LEG_H = 8.0               # clearance under the deck (air flow + drip space)
DECK_T = 4.5              # deck thickness
RIM_H = 5.0               # rim height above the deck
RIM_W = 4.5               # rim wall thickness

DECK_TOP = LEG_H + DECK_T
TOTAL_H = DECK_TOP + RIM_H

# ---------- deck ----------
deck = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(DECK_T)
    .edges("|Z").fillet(CR)
    .translate((0, 0, LEG_H))
)

# ---------- raised rim ----------
rim_outer = (
    cq.Workplane("XY").workplane(offset=DECK_TOP)
    .rect(L, W).extrude(RIM_H)
    .edges("|Z").fillet(CR)
)
rim_inner = (
    cq.Workplane("XY").workplane(offset=DECK_TOP - 1.0)
    .rect(L - 2 * RIM_W, W - 2 * RIM_W).extrude(RIM_H + 2.0)
    .edges("|Z").fillet(CR - RIM_W)
)
rim = rim_outer.cut(rim_inner)

# ---------- feet: two solid skids ----------
feet = None
for sx in (-1.0, 1.0):
    s = (
        cq.Workplane("XY")
        .box(10.0, 46.0, LEG_H)
        .edges("|Z").fillet(4.0)
        .translate((sx * 39.0, 0, LEG_H / 2.0))
    )
    feet = s if feet is None else feet.union(s)

body = deck.union(rim).union(feet)

# ---------- drainage slots through the deck ----------
slot_pts = [((i - 2.5) * 11.5, 0.0) for i in range(6)]
slot_cut = (
    cq.Workplane("XY").workplane(offset=LEG_H - 0.5)
    .pushPoints(slot_pts)
    .rect(6.0, 51.0)
    .extrude(DECK_T + 1.0)
)

result = body.cut(slot_cut)

# ---------- soften the rim lip ----------
result = result.faces(">Z").edges().chamfer(0.8)