import cadquery as cq

# ---- One-piece chip-bag clip: rigid slide-on clip with a tapered wedge slot ----
# Printed lying flat, slot opening facing down.  Length runs along X.

L          = 75.0    # clip length
V_TOP      = 10.0    # top of the straight slot section
W_MOUTH    = 4.0     # slot half-width at the mouth
W_TOP      = 1.25    # slot half-width at V_TOP
OUT_MOUTH  = 7.5     # outer half-width at the mouth
OUT_TOP    = 4.75    # outer half-width at V_TOP
CROWN      = 14.0    # outer crown apex
SLOT_CROWN = 11.5    # slot crown apex
GD         = 0.7     # grip-groove depth
GROOVES    = [(2.0, 3.0), (5.0, 6.0), (8.0, 9.0)]
GX0, GX1   = 3.0, L - 3.0   # groove extent along the clip

def half_w(v):
    return W_MOUTH - (W_MOUTH - W_TOP) * (v / V_TOP)

# ---- main body: smooth horseshoe profile, extruded, ends rounded ----
body = (cq.Workplane("YZ")
        .moveTo(OUT_MOUTH, 0.0)
        .lineTo(OUT_TOP, V_TOP)
        .threePointArc((0.0, CROWN), (-OUT_TOP, V_TOP))
        .lineTo(-OUT_MOUTH, 0.0)
        .lineTo(-W_MOUTH, 0.0)
        .lineTo(-W_TOP, V_TOP)
        .threePointArc((0.0, SLOT_CROWN), (W_TOP, V_TOP))
        .lineTo(W_MOUTH, 0.0)
        .close()
        .extrude(L))

body = body.faces(">X").edges().fillet(1.2)
body = body.faces("<X").edges().fillet(1.2)

# ---- grip grooves: V-notches cut into both slot faces ----
for v0, v1 in GROOVES:
    vm = 0.5 * (v0 + v1)
    for s in (1.0, -1.0):
        cutter = (cq.Workplane("YZ")
                  .moveTo(s * half_w(v0), v0)
                  .lineTo(s * (half_w(vm) + GD), vm)
                  .lineTo(s * half_w(v1), v1)
                  .close()
                  .extrude(GX1 - GX0)
                  .translate((GX0, 0, 0)))
        body = body.cut(cutter)

result = body