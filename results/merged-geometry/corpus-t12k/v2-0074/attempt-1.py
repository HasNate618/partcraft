import cadquery as cq

# ---------------- parameters (mm) ----------------
W          = 40.0    # overall width
T          = 5.0     # plate thickness
H_TOTAL    = 100.0   # overall height
TOP_T      = 5.0     # top bridge plate thickness
FRONT_H    = H_TOTAL - TOP_T          # 95 -> front face height
PANEL_GAP  = 26.0    # clear opening for a 25 mm panel (0.5 mm per side)
TAB_DROP   = 30.0    # down-hook drop behind the panel

HOOK_W     = 20.0    # coat hook width
HOOK_T     = 8.0     # coat hook material thickness
HOOK_PROJ  = 60.0    # forward projection from the outer plate face
HOOK_Z     = 10.0    # underside of hook above plate bottom
LIP_H      = 12.0    # up-turned retaining lip height

# panel front face at y = 0, back face at y = 25, top at z = 95
# front plate: y -5..0
front = (
    cq.Workplane("XY")
    .box(W, T, FRONT_H)
    .translate((0, -T / 2, FRONT_H / 2))
)

# top bridge over the panel: y -5..31
depth = T + PANEL_GAP + T             # 36
top = (
    cq.Workplane("XY")
    .box(W, depth, TOP_T)
    .translate((0, -T + depth / 2, FRONT_H + TOP_T / 2))
)

# down-hook behind the panel: y 26..31, drops 30 mm
tab = (
    cq.Workplane("XY")
    .box(W, T, TAB_DROP)
    .translate((0, T + PANEL_GAP + T / 2, FRONT_H - TAB_DROP / 2))
)

# coat hook: 8 mm thick arm + 8 mm retaining lip, extruded 20 mm wide
tip_y = -(HOOK_PROJ + T)               # -65  (60 mm in front of the y=-5 face)
hook = (
    cq.Workplane("YZ")
    .polyline(
        [
            (0, HOOK_Z),
            (tip_y, HOOK_Z),
            (tip_y, HOOK_Z + HOOK_T + LIP_H),
            (tip_y + HOOK_T, HOOK_Z + HOOK_T + LIP_H),
            (tip_y + HOOK_T, HOOK_Z + HOOK_T),
            (0, HOOK_Z + HOOK_T),
        ]
    )
    .close()
    .extrude(HOOK_W)
    .translate((-HOOK_W / 2, 0, 0))
)

result = front.union(top).union(tab).union(hook)