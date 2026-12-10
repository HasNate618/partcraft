import cadquery as cq

L, W, H, T = 70.0, 30.0, 20.0, 3.0
R_TOP = 4.0          # rounded top-back corner (2D profile)

# --- side profile -----------------------------------------------------------
# wedge: flat bottom, 20 mm thick end tapering to a 3 mm lip over 70 mm
prof = cq.Workplane("XZ").moveTo(0, 0).lineTo(L, 0).lineTo(L, T)

# slope runs from (0,20) to (70,3); blend it into the back face with R4
prof = (
    prof.lineTo(4.944, 18.799)                       # tangent point on the slope
    .threePointArc((1.528, 18.056), (0.0, 14.912))   # R4 arc tangent to x = 0
    .close()
)

body = prof.extrude(W / 2, both=True)

# --- soften the two vertical corners at the thick end
body = body.edges(cq.selectors.BoxSelector((-1, -16, -1), (1, 16, 21))).fillet(5.0)

# --- 10 mm thumb notch scooped across the top of the slope
nx = 25.0
nz = H - (H - T) * nx / L
body = body.cut(
    cq.Workplane("XZ").center(nx, nz).circle(5.0).extrude(W / 2 + 2, both=True)
)

# --- 5 mm lanyard hole through the width at the thick end
body = body.cut(
    cq.Workplane("XZ").center(10.0, 11.0).circle(2.5).extrude(W / 2 + 2, both=True)
)

result = body