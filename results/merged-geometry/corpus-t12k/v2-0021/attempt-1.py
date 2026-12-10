import cadquery as cq

# ---------------- parameters (mm) ----------------
L       = 100.0   # overall length: front face (x=0) -> back of hanging tab
W       = 60.0    # overall width
H       = 40.0    # overall height
BODY    = 80.0    # tray body length; the last 20 mm is the hanging tab
WALL    = 3.0     # wall thickness
LIP     = 15.0    # front lip height
TAB_T   = 6.0     # hanging tab thickness (top of tab = 40)
HOOK_T  = 4.0     # thickness of the small downturned hook at the far end
HOOK_D  = 10.0    # how far that hook hangs down
FL_F    = 5.0     # inner floor height at the front
FL_B    = 10.0    # inner floor height at the back (slopes down to the front)
SLOPE_X = 3.0     # x where the sloped rim starts (flat 15 mm lip in front of it)


def prism(pts, y0, y1):
    """Extrude a closed polygon given in the global XZ plane along +Y."""
    w = cq.Wire.makePolygon([cq.Vector(p[0], 0.0, p[1]) for p in pts], close=True)
    f = cq.Face.makeFromWires(w)
    s = cq.Solid.extrudeLinear(f, [], cq.Vector(0.0, y1 - y0, 0.0))
    return s.translate(cq.Vector(0.0, y0, 0.0))


# ---------------- outer silhouette (XZ) ----------------
tab_under = H - TAB_T                 # 34
hook_bot = tab_under - HOOK_D         # 24

outer_pts = [
    (0.0, 0.0),                       # front bottom
    (BODY, 0.0),                      # back bottom
    (BODY, tab_under),                # up the back face to the tab underside
    (L - HOOK_T, tab_under),          # along the tab underside
    (L - HOOK_T, hook_bot),           # down the hook inner face
    (L, hook_bot),                    # hook bottom
    (L, H),                           # up the hook outer face to the tab top
    (BODY, H),                        # tab top back to the tray back face
    (SLOPE_X, LIP),                   # sloped rim of the side walls
    (0.0, LIP),                       # flat 15 mm front lip top
]

# ---------------- inner cavity silhouette (XZ) ----------------
cav_pts = [
    (WALL, FL_F),                     # inside of the front lip, at floor
    (BODY - WALL, FL_B),              # sloped draining floor, at the back
    (BODY - WALL, H + 5.0),           # up the inside of the back wall (open top)
    (WALL, H + 5.0),                  # across the open top
]

blank = prism(outer_pts, -W / 2.0, W / 2.0)
cavity = prism(cav_pts, -(W / 2.0 - WALL), W / 2.0 - WALL)

solid = blank.cut(cavity)

# ---------------- six 5 mm drainage holes ----------------
for x in (20.0, 48.0):
    for y in (-17.0, 0.0, 17.0):
        drill = cq.Solid.makeCylinder(2.5, H, cq.Vector(x, y, -1.0), cq.Vector(0, 0, 1))
        solid = solid.cut(drill)

result = cq.Workplane(obj=solid)