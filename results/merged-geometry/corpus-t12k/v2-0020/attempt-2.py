import cadquery as cq

# ---- parameters (mm) ----
L, W, H = 96.0, 66.0, 16.0        # outside footprint / wall height
WALL, FLOOR = 3.0, 3.0            # wall thickness / floor thickness
R_OUT, R_IN = 10.0, 7.0           # corner radii
RIB_W, RIB_H, RIB_HALF_L = 5.0, 6.0, 44.5   # sponge-rest ribs
INNER_L, INNER_W = L - 2 * WALL, W - 2 * WALL

# ---- shell: rounded rectangular tray ----
body = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z").fillet(R_OUT)
)

cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(INNER_L, INNER_W)
    .extrude(H + 1.0)
    .edges("|Z").fillet(R_IN)
)
body = body.cut(cavity)

# ---- drainage slots through the floor (run across the width) ----
slot_w = 4.0
slot_len = INNER_W - 2.0
for x in (-32.0, -16.0, 0.0, 16.0, 32.0):
    s = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(x, 0.0)
        .rect(slot_w, slot_len)
        .extrude(FLOOR + 2.0)
    )
    body = body.cut(s)

# ---- ribs that lift the sponge off the floor (chamfered tops) ----
ribs = None
for y in (-19.0, 0.0, 19.0):
    pts = [
        (-RIB_W / 2, FLOOR),
        (RIB_W / 2, FLOOR),
        (RIB_W / 2, FLOOR + RIB_H - 1.5),
        (1.0, FLOOR + RIB_H),
        (-1.0, FLOOR + RIB_H),
        (-RIB_W / 2, FLOOR + RIB_H - 1.5),
    ]
    r = (
        cq.Workplane("YZ")
        .center(y, 0.0)
        .polyline(pts)
        .close()
        .extrude(RIB_HALF_L, both=True)
    )
    ribs = r if ribs is None else ribs.union(r)
body = body.union(ribs)

# ---- side vents for cross-flow of air under the sponge ----
for sy in (-1.0, 1.0):
    for x in (-24.0, 24.0):
        v = (
            cq.Workplane("XY")
            .workplane(offset=FLOOR + 1.0)
            .center(x, sy * (W / 2 - WALL / 2))
            .rect(20.0, WALL + 2.0)
            .extrude(5.0)
        )
        body = body.cut(v)

# ---- finger grip scallops in both end walls ----
grip = (
    cq.Workplane("XY")
    .circle(5.0)
    .extrude(L + 20.0)
    .rotate((0, 0, 0), (0, 1, 0), 90)
    .translate((-(L / 2 + 10.0), 0.0, H))
)
body = body.cut(grip)

result = body