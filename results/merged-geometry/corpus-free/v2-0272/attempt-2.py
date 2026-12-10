import cadquery as cq

# ---------------- parameters ----------------
L, W, H = 400.0, 100.0, 90.0   # outer length (X), width (Y), height (Z)
tw, tf   = 3.0, 4.0            # wall thickness, floor thickness
ch_w     = 41.0                # clear channel width -> grips a 40 mm rail (0.5 mm/side)
hook_h   = 60.0                # downward channel depth
ht       = 3.0                 # hook wall thickness
top_t    = 3.0                 # hook top plate thickness
drain_d  = 6.0                 # drain hole diameter

# ---------------- planter body ----------------
body = cq.Workplane("XY").box(L, W, H, centered=False)          # 0..L, 0..W, 0..H
cavity = (cq.Workplane("XY")
          .box(L - 2*tw, W - 2*tw, H - tf + 1.0, centered=False)
          .translate((tw, tw, tf)))
body = body.cut(cavity)

# ---------------- hook: inverted-U channel on the back (Y < 0) ----------------
z_top  = H                    # hook flush with rim = 90
z_ceil = H - top_t            # channel ceiling  = 87
y_out  = -(ch_w + ht)         # hook outer face  = -44
leg_bot = z_ceil - hook_h     # leg bottom       = 27  (channel 60 mm deep)

prof = [
    (y_out,   leg_bot),       # outer bottom of hanging leg
    (-ch_w,   leg_bot),       # inner bottom of hanging leg
    (-ch_w,   z_ceil),        # channel ceiling, inner
    (tw,      z_ceil),        # ceiling runs into back wall
    (tw,      z_top),         # top of back wall
    (y_out,   z_top),         # top outer corner
]
hook = cq.Workplane("YZ").polyline(prof).close().extrude(L)

result = body.union(hook)

# fillet the re-entrant corners of the hook channel (toner: strength + rail nest)
sel_back = cq.selectors.BoxSelector((-2.0, -1.5, z_ceil - 1.0), (L + 2.0, 1.5, z_ceil + 1.0))
sel_leg  = cq.selectors.BoxSelector((-2.0, -ch_w - 1.5, z_ceil - 1.0), (L + 2.0, -ch_w + 1.5, z_ceil + 1.0))
try:
    result = result.edges(sel_back).fillet(4.0)
    result = result.edges(sel_leg).fillet(3.0)
except Exception:
    result = body.union(hook)

# ---------------- four drain holes in the floor ----------------
for x in (80.0, 160.0, 240.0, 320.0):
    result = result.cut(
        cq.Workplane("XY").workplane(offset=-2.0).center(x, W/2.0)
        .circle(drain_d/2.0).extrude(tf + 4.0)
    )

result = result.clean()