import cadquery as cq

# ---------------- Base ----------------
BASE_X, BASE_Y, BASE_H, BASE_R = 90.0, 120.0, 10.0, 26.0

base = (
    cq.Workplane("XY")
    .rect(BASE_X, BASE_Y)
    .extrude(BASE_H)
    .edges("|Z")
    .fillet(BASE_R)
    .edges(">Z")
    .chamfer(2.5)
)

# ---------------- Post (tapered) ----------------
POST_Z0, POST_Z1 = 6.0, 212.0
R0, R1 = 17.0, 9.5

post = cq.Workplane("XY").workplane(offset=POST_Z0).circle(R0).workplane(offset=(POST_Z1 - POST_Z0)).circle(R1).loft(combine=True)

# small blend collar at the base of the post
collar = cq.Workplane("XY").workplane(offset=BASE_H - 0.5).circle(R0 + 3.0).workplane(offset=8.0).circle(R0 + 0.6).loft(combine=True)

# ---------------- Top cradle (anvil / T-bar) ----------------
BAR_CZ = 228.0     # bar centre height
BAR_HH = 11.0      # bar half height  -> bar 22 tall
BAR_HL = 55.0      # bar half length  -> bar 110 long
BAR_T = 24.0       # thickness in Y

# 2D profile in the XZ plane: rounded-end bar with 45-50 deg tapered underside web
pts = [
    (-BAR_HL + BAR_HH, BAR_CZ + BAR_HH),
    (BAR_HL - BAR_HH, BAR_CZ + BAR_HH),
]
prof = cq.Workplane("XZ").moveTo(pts[0][0], pts[0][1]).lineTo(pts[1][0], pts[1][1])
# right rounded end
prof = prof.threePointArc((BAR_HL, BAR_CZ), (BAR_HL - BAR_HH, BAR_CZ - BAR_HH))
# underside of bar going inboard to the web
prof = prof.lineTo(34.0, BAR_CZ - BAR_HH)
# 48 deg taper down to post
prof = prof.lineTo(10.0, POST_Z1 - 12.0)
# across the bottom of the web
prof = prof.lineTo(-10.0, POST_Z1 - 12.0)
# taper back up
prof = prof.lineTo(-34.0, BAR_CZ - BAR_HH)
prof = prof.lineTo(-BAR_HL + BAR_HH, BAR_CZ - BAR_HH)
# left rounded end
prof = prof.threePointArc((-BAR_HL, BAR_CZ), (-BAR_HL + BAR_HH, BAR_CZ + BAR_HH))
prof = prof.close()

top = prof.extrude(BAR_T / 2.0, both=True)

result = base.union(post).union(collar).union(top)

result = result.clean()