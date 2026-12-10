import cadquery as cq

# ---------------------------------------------------------------
# Pot-lid rest : 140 x 80 x 50 mm, V cradle, 20 mm drip-tray recess
# Coordinate frame:  X = length (rear -70 .. front +70)
#                    Y = width  (-40 .. +40)
#                    Z = height (  0 ..  50)
# ---------------------------------------------------------------

# ---- outer cross-section (XZ), extruded across the 80 mm width
pts = [
    (-70.0,  0.0),   # rear bottom
    ( 70.0,  0.0),   # front bottom
    ( 70.0, 34.0),   # front lip
    ( 20.0, 26.0),   # shallow front flank of the V cradle
    (  0.0, 26.0),   # 20 mm wide cradle floor
    (-14.0, 50.0),   # steep rear flank = back-rest (30 deg from vertical)
    (-70.0, 50.0),   # rear top
]

body = cq.Workplane("XZ").polyline(pts).close().extrude(40, both=True)

# ---- round both end faces (all the way round the profile)
body = body.faces(">Y").edges().fillet(5.0)
body = body.faces("<Y").edges().fillet(5.0)

# ---- soften the two cradle creases
body = body.edges("|Y").edges(cq.selectors.BoxSelector((-1.0, -45, 25.0), (1.0, 45, 27.0))).fillet(2.0)
body = body.edges("|Y").edges(cq.selectors.BoxSelector((19.0, -45, 25.0), (21.0, 45, 27.0))).fillet(2.0)

# ---- soften the top edge of the back-rest (where the lid leans)
body = body.edges("|Y").edges(cq.selectors.BoxSelector((-15.0, -45, 49.0), (-13.0, 45, 51.0))).fillet(3.0)

# ---- 20 mm deep drip-tray recess underneath, 4 mm walls, drafted
cav = (
    cq.Workplane("XY")
    .workplane(offset=-1.0).rect(132.0, 72.0)
    .workplane(offset=21.0).rect(92.0, 32.0)
    .loft(ruled=True)
)

result = body.cut(cav)

# ---- small chamfer on the recess mouth (print / handling)
result = result.faces("<Z").edges().chamfer(0.6)