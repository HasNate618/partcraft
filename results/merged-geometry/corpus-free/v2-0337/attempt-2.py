import cadquery as cq

H = 62.0; R_BOT = 32.0; R_TOP = 37.0; WALL = 3.0; FLOOR = 5.0; TOP_CUT = H + 2.0

body = (cq.Workplane("XY").circle(R_BOT)
        .workplane(offset=H).circle(R_TOP).loft(ruled=True))
body = body.edges("<Z").fillet(3.0)

cavity = (cq.Workplane("XY").workplane(offset=FLOOR).circle(R_BOT - WALL)
          .workplane(offset=TOP_CUT - FLOOR).circle(R_TOP - WALL).loft(ruled=True))
cavity = cavity.edges("<Z").fillet(3.0)
body = body.cut(cavity)

# probe: 1mm thick horizontal slice at z = 30 (mid height) -> volume == material area
slab = cq.Workplane("XY").workplane(offset=30.0).rect(200, 200).extrude(1.0)
result = body.intersect(slab)