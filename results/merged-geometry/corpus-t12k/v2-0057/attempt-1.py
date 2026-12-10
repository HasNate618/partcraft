import cadquery as cq

# ---- Book page-weight: a shallow arch bridge across the open book gutter ----
W, D, H = 130.0, 56.0, 22.0   # across the spine, along the spine, total height
A = 13.0                      # arch rise over the gutter
PAD = 10.0                    # flat contact pad width at each end
CORNER = 12.0                 # plan-view corner radius
CHAM_TOP = 3.0                # top perimeter chamfer
APEX_R = 5.0                  # softening of the arch ridge

xpad = W / 2.0 - PAD          # inner edge of contact pads

# ---- cross section in the XZ plane: flat top, arched underside -------------
pts = [
    (-W / 2.0, 0.0),      # outer bottom, left pad
    (-xpad, 0.0),         # pad -> arch transition
    (0.0, A),             # arch apex over the gutter
    (xpad, 0.0),          # arch -> pad transition
    (W / 2.0, 0.0),       # outer bottom, right pad
    (W / 2.0, H),         # top right
    (-W / 2.0, H),        # top left
]

prof = cq.Workplane("XZ").polyline(pts).close().extrude(D + 40, both=True)

# ---- rounded plan outline, intersected to trim the slab -------------------
plan = cq.Workplane("XY").rect(W, D).extrude(H).edges("|Z").fillet(CORNER)
body = prof.intersect(plan)

# ---- break the page-contact edges ----------------------------------------
try:
    body = body.edges(cq.selectors.BoxSelector((-W, -D, -0.5), (W, D, 0.5))).chamfer(1.0)
except Exception:
    pass

# ---- soften the arch ridge that sits over the gutter ---------------------
try:
    body = body.edges(
        cq.selectors.BoxSelector((-0.5, -D, A - 0.5), (0.5, D, A + 0.5))
    ).fillet(APEX_R)
except Exception:
    pass

# ---- chamfer the top perimeter (this face goes down on the print bed) ----
try:
    body = body.faces(">Z").edges().chamfer(CHAM_TOP)
except Exception:
    pass

result = body