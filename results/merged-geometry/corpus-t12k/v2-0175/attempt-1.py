import cadquery as cq

# ---- dimensions (mm) ----
L = 45.0        # overall length of the wedge body (X)
W = 22.0        # overall width (Y)
H = 18.0        # overall height (Z) at the slotted (front) end
BACK_H = 8.0    # height at the rear (tab) end  -> wedge slope
SLOT_W = 6.0    # slot width for the 5 mm frame edge
SLOT_D = 12.0   # slot depth into the body
TAB_PROJ = 8.0  # thumb tab projection from the back
TAB_W = 10.0    # thumb tab width
TAB_T = 4.0     # thumb tab (and wall) thickness
CHAM = 2.0      # base chamfer

# ---- wedge body: side profile in XZ, tall at the slotted front ----
profile = [(0, 0), (L, 0), (L, BACK_H), (0, H)]
body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .extrude(W / 2.0, both=True)
)

# ---- thumb tab: 10 wide, 4 thick, projecting 8 mm from the back, flush with base ----
tab = (
    cq.Workplane("XY")
    .box(TAB_PROJ, TAB_W, TAB_T)
    .translate((L + TAB_PROJ / 2.0, 0, TAB_T / 2.0))
)

wedge = body.union(tab)

# ---- slot 6 wide x 12 deep, cut from the front end, full height ----
slot = (
    cq.Workplane("XY")
    .box(SLOT_D + 2.0, SLOT_W, H + 4.0)
    .translate(((SLOT_D - 2.0) / 2.0, 0, H / 2.0))
)
wedge = wedge.cut(slot)

# ---- 2 mm chamfer on the base (outer perimeter only, slot walls left sharp) ----
bottom_face = wedge.faces("<Z").val()
keep = []
for e in bottom_face.outerWire().Edges():
    c = e.Center()
    if abs(c.y) < 3.5 and c.x < 6.0:
        continue  # inside the slot notch
    keep.append(e)

result = wedge.newObject(keep).chamfer(CHAM)