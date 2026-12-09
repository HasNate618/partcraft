import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
HEX_AF       = 13.4    # socket width across flats (M8 hex head = 13 mm + 0.4 clearance)
SOCKET_DEPTH = 9.0     # depth of the hex socket
BODY_H       = 22.0    # overall knob height
R_MEAN       = 19.0    # mean grip radius
R_WAVE       = 1.5     # grip wave amplitude -> peaks 20.5, valleys 17.5
LOBES        = 8       # number of grip flutes
LEAD_IN      = 2.5     # chamfered socket mouth
TOP_FILLET   = 2.0
BOT_FILLET   = 1.5
NSAMP        = 72

HEX_D = HEX_AF / math.cos(math.radians(30))   # circumscribed dia. of the hexagon

# ---- wavy grip profile: one closed periodic spline ----
pts = []
for i in range(NSAMP):
    t = 2.0 * math.pi * i / NSAMP
    r = R_MEAN + R_WAVE * math.cos(LOBES * t)
    pts.append(cq.Vector(r * math.cos(t), r * math.sin(t), 0.0))

edge = cq.Edge.makeSpline(pts, periodic=True)
wire = cq.Wire.assembleEdges([edge])
face = cq.Face.makeFromWires(wire)

knob = cq.Workplane("XY").add(face).extrude(BODY_H)

# ---- soften the rim edges ----
knob = knob.faces(">Z").edges().fillet(TOP_FILLET)
knob = knob.faces("<Z").edges().fillet(BOT_FILLET)

# ---- hex socket, cut from below ----
hex_cutter = (
    cq.Workplane("XY", origin=(0, 0, -1.0))
    .polygon(6, HEX_D)
    .extrude(SOCKET_DEPTH + 1.0)
)

# ---- chamfered mouth so it drops onto the bolt head easily ----
lead_in = (
    cq.Workplane("XY", origin=(0, 0, -1.0))
    .circle(HEX_D / 2.0 + LEAD_IN + 1.0)
    .workplane(offset=LEAD_IN + 1.0)
    .circle(HEX_D / 2.0)
    .loft(ruled=True)
)

result = knob.cut(hex_cutter).cut(lead_in)

solids = result.solids().vals()
assert len(solids) == 1, f"expected 1 solid, got {len(solids)}"
result = solids[0]