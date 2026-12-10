import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W = 124.0, 94.0      # outer footprint
H = 28.0                # tray height (excluding feet)
base_t = 5.0            # floor thickness
wall_t = 5.0            # wall thickness
corner_r = 16.0
foot_h, foot_d = 3.0, 16.0
rail_h = 12.0           # end-wall (retaining rail) height

# ---------------- shelled tray ------------------
outer = cq.Workplane("XY").rect(L, W).extrude(H).edges("|Z").fillet(corner_r)
outer = outer.faces(">Z").edges().chamfer(2.0)          # soft top rim (outer)

cavity = (
    cq.Workplane("XY")
    .workplane(offset=base_t)
    .rect(L - 2 * wall_t, W - 2 * wall_t)
    .extrude(H)
    .edges("|Z")
    .fillet(corner_r - wall_t)
)
cavity = cavity.faces("<Z").edges().fillet(3.0)         # cove where floor meets walls
tray = outer.cut(cavity)

# ---- cut the two end walls down to a low retaining rail (grab notch) ----
for s in (-1, 1):
    notch = (
        cq.Workplane("XY")
        .box(2 * wall_t + 6, 60, H - rail_h)
        .translate((s * (L / 2 - wall_t / 2), 0, rail_h + (H - rail_h) / 2))
    )
    tray = tray.cut(notch)

# ---- soften the wall tops ----
tray = tray.faces(">Z").edges().fillet(1.5)

# ---- floor ribs: sponge sits on these, off the wet floor ----
rib_a = cq.Workplane("XY").workplane(offset=base_t).center(-30, 0).rect(5, 88).extrude(3)
rib_b = cq.Workplane("XY").workplane(offset=base_t).center(30, 0).rect(5, 88).extrude(3)
ribs = rib_a.union(rib_b).edges(">Z").fillet(1.0)
tray = tray.union(ribs)

# ---- feet: lift the floor so water drains and air circulates ----
foot_pts = [
    (L / 2 - 14, W / 2 - 14), (-(L / 2 - 14), W / 2 - 14),
    (L / 2 - 14, -(W / 2 - 14)), (-(L / 2 - 14), -(W / 2 - 14)),
]
feet = (
    cq.Workplane("XY")
    .workplane(offset=-foot_h)
    .pushPoints(foot_pts)
    .circle(foot_d / 2)
    .extrude(foot_h)
)
tray = tray.union(feet)

# ---- drain holes through the floor ----
drain_pts = [
    (0, -30), (0, 0), (0, 30),
    (-50, -22), (-50, 22), (50, -22), (50, 22),
]
drain = (
    cq.Workplane("XY")
    .workplane(offset=-1)
    .pushPoints(drain_pts)
    .circle(4)
    .extrude(base_t + 2)
)
tray = tray.cut(drain)

result = tray