import cadquery as cq
from cadquery import selectors

# ---- dimensions (mm) ----
FLANGE_R = 14.0        # base flange radius  (28 dia)
FLANGE_T = 4.0
NECK_R_BOT = 11.0
NECK_R_TOP = 8.0
WAIST_Z = 12.0
GRIP_R = 19.0          # grip dia 38
GRIP_Z = 24.0          # widest point height (finger clearance under rim)
TOP_Z = 31.0
BOLT_D = 5.5           # M5 clearance
CBORE_D = 9.4          # M5 socket head dia 8.5
CBORE_DEPTH = 5.6


def edge_at(wp, p):
    return wp.edges(selectors.NearestToPointSelector(p))


# ---- base flange ----
knob = cq.Workplane("XY").circle(FLANGE_R).extrude(FLANGE_T)

# ---- neck cone (slight inward taper -> comfortable waist) ----
neck = (cq.Workplane("XY")
        .workplane(offset=FLANGE_T)
        .circle(NECK_R_BOT)
        .workplane(offset=WAIST_Z - FLANGE_T)
        .circle(NECK_R_TOP)
        .loft(combine=False))
knob = knob.union(neck)

# ---- grip underside flare: ~47 deg from horizontal = printable overhang ----
flare = (cq.Workplane("XY")
         .workplane(offset=WAIST_Z)
         .circle(NECK_R_TOP)
         .workplane(offset=GRIP_Z - WAIST_Z)
         .circle(GRIP_R)
         .loft(combine=False))
knob = knob.union(flare)

# ---- grip rim band ----
rim = (cq.Workplane("XY")
       .workplane(offset=GRIP_Z)
       .circle(GRIP_R)
       .extrude(TOP_Z - GRIP_Z))
knob = knob.union(rim)

# ---- soften the edges (all circular, safe fillets) ----
knob = edge_at(knob, (FLANGE_R, 0, FLANGE_T)).fillet(1.5)      # flange top outer
knob = edge_at(knob, (NECK_R_BOT, 0, FLANGE_T)).fillet(1.0)    # flange / neck
knob = edge_at(knob, (NECK_R_TOP, 0, WAIST_Z)).fillet(2.0)     # waist
knob = edge_at(knob, (GRIP_R, 0, GRIP_Z)).fillet(1.5)          # widest point
knob = edge_at(knob, (GRIP_R, 0, TOP_Z)).fillet(5.0)           # top round-over
knob = edge_at(knob, (FLANGE_R, 0, 0.0)).chamfer(0.8)          # bed-contact edge

# ---- single through-bolt mounting (fixes the stripped knob) ----
knob = knob.cut(cq.Workplane("XY")
                .workplane(offset=-1.0)
                .circle(BOLT_D / 2)
                .extrude(TOP_Z + 2.0))

knob = knob.cut(cq.Workplane("XY")
                .workplane(offset=TOP_Z - CBORE_DEPTH)
                .circle(CBORE_D / 2)
                .extrude(CBORE_DEPTH + 1.5))

result = knob