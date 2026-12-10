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
    .chamfer(3.0)
)

# ---------------- Post (tapered) ----------------
POST_Z0, POST_Z1 = 8.0, 200.0
R0, R1 = 18.0, 10.0

post = (
    cq.Workplane("XY")
    .workplane(offset=POST_Z0)
    .circle(R0)
    .workplane(offset=POST_Z1 - POST_Z0)
    .circle(R1)
    .loft(combine=True)
)

# ---------------- Top cradle ----------------
BAR_CZ = 228.0   # bar centre height
BAR_HH = 11.0    # bar half height  -> 22 tall
BAR_HL = 55.0    # bar half length  -> 110 long
BAR_T = 22.0     # thickness in Y

# flat slab body of the bar (slightly shorter than full length)
bar_body = (
    cq.Workplane("XZ")
    .center(0.0, BAR_CZ)
    .rect(2.0 * (BAR_HL - BAR_HH), 2.0 * BAR_HH)
    .extrude(BAR_T / 2.0, both=True)
)

# rounded ends (cylinders along Y -> semicircular ends in the XZ silhouette)
end_r = (
    cq.Workplane("XZ")
    .center(BAR_HL - BAR_HH, BAR_CZ)
    .circle(BAR_HH)
    .extrude(BAR_T / 2.0, both=True)
)
end_l = (
    cq.Workplane("XZ")
    .center(-(BAR_HL - BAR_HH), BAR_CZ)
    .circle(BAR_HH)
    .extrude(BAR_T / 2.0, both=True)
)

# tapered gusset under the bar, 45 deg, joining down to the post
WEB_T = 20.0
web_pts = [(-9.0, 172.0), (9.0, 172.0), (50.0, 220.0), (-50.0, 220.0)]
web = (
    cq.Workplane("XZ")
    .polyline(web_pts)
    .close()
    .extrude(WEB_T / 2.0, both=True)
)

top = bar_body.union(end_r).union(end_l).union(web)

# ---------------- Assemble ----------------
result = base.union(post).union(top).clean()