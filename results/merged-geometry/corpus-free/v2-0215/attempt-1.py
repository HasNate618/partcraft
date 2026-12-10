import cadquery as cq

H     = 110.0   # overall height
BASE  = 6.0     # floor thickness
WALL  = 4.0     # side wall thickness
R_BOT = 33.0    # outer radius at the bottom
R_TOP = 37.0    # outer radius at the rim
DIV0  = 10.0    # divider wall faces (x)
DIV1  = 14.0
CH    = 2.0     # rim chamfer

# ---- outer shell: tapered cylinder with rounded base edge ------------------
outer = cq.Workplane(obj=cq.Solid.makeCone(R_BOT, R_TOP, H))
outer = outer.edges("<Z").fillet(3.0)

# ---- inner cavity ---------------------------------------------------------
cavity = cq.Workplane(obj=cq.Solid.makeCone(
    R_BOT - WALL, R_TOP - WALL, H - BASE, pnt=cq.Vector(0, 0, BASE)))
cavity_ext = cq.Workplane(obj=cq.Solid.makeCone(
    R_BOT - WALL + 0.8, R_TOP - WALL + 0.8, H - BASE, pnt=cq.Vector(0, 0, BASE)))

body = outer.cut(cavity)

# ---- divider wall: narrow toothbrush slot + wide toothpaste bay -----------
divider = (cq.Workplane("XY")
           .center((DIV0 + DIV1) / 2.0, 0)
           .box(DIV1 - DIV0, 80.0, H, centered=(True, True, False))
           .intersect(cavity_ext))
body = body.union(divider)

# ---- chamfer the outer rim edge -------------------------------------------
rim_cut = (cq.Workplane("XZ")
           .moveTo(R_TOP - CH, H)
           .lineTo(R_TOP + 1.0, H)
           .lineTo(R_TOP + 1.0, H - CH - 1.0)
           .close()
           .revolve(360, (0, 0, 0), (0, 1, 0)))
body = body.cut(rim_cut)

# ---- drain holes through the base -----------------------------------------
for (hx, hy) in [(-16, 0), (-7, 16), (-7, -16), (21, 9), (21, -9)]:
    body = body.cut(cq.Workplane("XY").workplane(offset=-1.0)
                    .center(hx, hy).circle(3.0).extrude(BASE + 2.0))

result = body