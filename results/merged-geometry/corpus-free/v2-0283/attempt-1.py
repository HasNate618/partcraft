import cadquery as cq

# ---- parameters -------------------------------------------------------
R_OUT, R_IN = 35.0, 32.5          # OD 70, wall 2.5
H, FLOOR    = 110.0, 3.0          # overall height, floor thickness
TAB_W       = 46.0                # back tab width
TAB_T       = 5.0                 # tab plate thickness (thin -> screw head clearance)
TAB_DEPTH   = 20.0                # tab projects 20 mm behind the cup's rear tangent
TAB_Z0, TAB_Z1 = 25.0, 96.0       # tab vertical extent
KEY_HOLE_R  = 6.0                 # keyhole entry hole dia 12
KEY_SLOT_W  = 5.0                 # keyhole slot width
KEY_HOLE_Z  = 84.0                # entry hole centre height
SLOT_Z0     = 66.0                # slot bottom
WEB_TOP     = 64.0                # gusset top (stays clear of the screw head)

Y_REAR = -R_OUT                   # -35 : rear of cup
Y_TAB_FRONT = Y_REAR - TAB_DEPTH + TAB_T     # -50
Y_TAB_BACK  = Y_REAR - TAB_DEPTH             # -55

# ---- cup body ---------------------------------------------------------
cup = cq.Workplane("XY").circle(R_OUT).extrude(H)
cup = cup.faces("<Z").edges().fillet(2.0)

# ---- back tab plate ---------------------------------------------------
plate = (cq.Workplane("XY")
         .box(TAB_W, TAB_T, TAB_Z1 - TAB_Z0)
         .translate((0, Y_TAB_FRONT + TAB_T / 2.0, (TAB_Z0 + TAB_Z1) / 2.0)))

# ---- connecting gusset (45deg+ self-supporting slope, no supports) ----
gusset = (cq.Workplane("YZ")
          .polyline([(Y_TAB_BACK + 2.0, TAB_Z0),      # (-53, 25) sits inside the plate
                     (Y_TAB_BACK + 2.0, WEB_TOP),     # (-53, 64)
                     (-21.0, WEB_TOP)])               # (-21, 64) buried in the bore
          .close()
          .extrude(TAB_W)
          ).translate((-TAB_W / 2.0, 0, 0))           # centre on X

body = cup.union(plate).union(gusset)

# ---- hollow the cup (keeps the interior perfectly cylindrical) --------
bore = (cq.Workplane("XY").workplane(offset=FLOOR)
        .circle(R_IN).extrude(H + 10))
body = body.cut(bore)

# ---- keyhole slot through the tab ------------------------------------
hole = cq.Solid.makeCylinder(KEY_HOLE_R, 20.0,
                             cq.Vector(0, Y_TAB_BACK - 5.0, KEY_HOLE_Z),
                             cq.Vector(0, 1, 0))
slot = cq.Solid.makeBox(KEY_SLOT_W, 20.0, KEY_HOLE_Z - SLOT_Z0 + 2.0,
                        cq.Vector(-KEY_SLOT_W / 2.0, Y_TAB_BACK - 5.0, SLOT_Z0))
body = body.cut(cq.Workplane(obj=hole)).cut(cq.Workplane(obj=slot))

result = body.clean()