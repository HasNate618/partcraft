import cadquery as cq

L = 80.0            # length along the rail (Y axis)
Ro = 34.0           # outer radius  (28 + 6 mm wall)
Ri = 28.0           # bore radius    (56 mm inner diameter)
MOUTH = 40.0        # clear opening at the front
EAR_W = 10.0        # ear width along the rail
E_X0, E_X1 = 20.0, 32.0   # ear radial extent
E_ZBOT, E_ZC, E_R = 11.0, 31.0, 6.0   # ear bottom, bolt/cap centre, cap radius
BOLT_D = 6.0

# body: 68 mm cylinder along Y
body = cq.Workplane("XZ").circle(Ro).extrude(L / 2.0, both=True)

# ear (lug) profile in the XZ plane: block with a rounded head around the bolt hole
lug = (
    cq.Workplane("XZ")
    .moveTo(E_X0, E_ZBOT)
    .lineTo(E_X1, E_ZBOT)
    .lineTo(E_X1, E_ZC)
    .threePointArc((E_X0 + E_R, E_ZC + E_R), (E_X0, E_ZC))
    .close()
    .extrude(EAR_W / 2.0, both=True)
)

body = body.union(lug).union(lug.mirror("YZ"))

# bore
body = body.cut(cq.Workplane("XZ").circle(Ri).extrude(L / 2.0 + 2.0, both=True))

# C mouth: 40 mm clear slot from the front (+Z)
body = body.cut(cq.Workplane("XY").box(MOUTH, L + 4.0, 60.0).translate((0, 0, 30.0)))

# 6 mm bolt holes through both ears, axis along X
for s in (1.0, -1.0):
    body = body.cut(
        cq.Workplane("YZ")
        .circle(BOLT_D / 2.0)
        .extrude((E_X1 - E_X0) / 2.0 + 2.0, both=True)
        .translate((s * (E_X0 + E_X1) / 2.0, 0.0, E_ZC))
    )

# lead-in chamfers on the mouth lips (helps snap over the rail)
body = body.edges(cq.selectors.NearestToPointSelector((E_X0, 0.0, 19.6))).chamfer(0.8)
body = body.edges(cq.selectors.NearestToPointSelector((-E_X0, 0.0, 19.6))).chamfer(0.8)

result = body