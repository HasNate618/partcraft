import cadquery as cq

# ---------------- parameters (mm) ----------------
BASE_L   = 160.0   # X: length along the dryer barrel axis
BASE_W   = 110.0   # Y: depth (front/back)
BASE_T   = 7.0
CORNER_R = 14.0

FIN_X    = 55.0    # distance of each fin from centre (barrel rests on both)
FIN_T    = 13.0    # fin thickness in X (handle drops through the 96 mm gap)
FIN_TOP  = 180.0   # top edge of the fins
V_APEX_Z = 120.0   # bottom of the V cradle
V_HALF   = (FIN_TOP - V_APEX_Z) * 0.5773502691896257   # tan(30deg) -> printable walls

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .box(BASE_L, BASE_W, BASE_T, centered=(True, True, False))
    .edges("|Z").fillet(CORNER_R)
    .edges(">Z").chamfer(0.8)
)

# ---------------- V cradle cutter (45deg included? no: 60deg, 30deg off vertical) -------------
vcut = (
    cq.Workplane("YZ")
    .polyline([(-V_HALF, FIN_TOP + 5.0), (V_HALF, FIN_TOP + 5.0), (0.0, V_APEX_Z)])
    .close()
    .extrude(300.0)
    .translate((-150.0, 0.0, 0.0))
)

# ---------------- fin profile (in YZ plane: local x = Y, local y = Z) ----------------
prof_pts = [
    (-46.0, 0.0), (46.0, 0.0),
    (40.0, 60.0), (35.0, 120.0), (44.0, FIN_TOP),
    (-44.0, FIN_TOP), (-35.0, 120.0), (-40.0, 60.0),
]

def make_fin(xc):
    f = (
        cq.Workplane("YZ")
        .polyline(prof_pts).close()
        .extrude(FIN_T)
        .edges("|X").fillet(3.0)
        .translate((xc - FIN_T / 2.0, 0.0, 0.0))
        .cut(vcut)
    )
    return f

result = base.union(make_fin(FIN_X)).union(make_fin(-FIN_X))

# soften/strengthen the joint where the fins grow out of the base plate
for x0, x1 in ((FIN_X - 9.0, FIN_X + 9.0), (-FIN_X - 9.0, -FIN_X + 9.0)):
    result = result.edges(
        cq.selectors.BoxSelector((x0, -48.0, 6.5), (x1, 48.0, 7.6))
    ).fillet(2.0)