import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
HEAD_AF     = 22.0      # hex head across flats
HEAD_H      = 9.0       # hex head height
FLANGE_D    = 26.0      # sealing flange diameter
FLANGE_T    = 2.0       # flange thickness
BODY_LEN    = 15.0      # tapered threaded body length
BODY_D_TOP  = 21.25     # thread OD at flange end (1/2" NPT major dia)
BODY_D_TIP  = 20.30     # thread OD at tip (NPT 1:16 taper over 15 mm)
SOCKET_AF   = 8.0       # internal hex socket across flats
SOCKET_DEP  = 5.0       # internal hex socket depth
WIRE_D      = 4.0       # safety-wire cross hole diameter
WIRE_DROP   = 4.0       # cross hole centre below the head/flange face
CHAM        = 1.0       # entry chamfer

cos30 = math.cos(math.radians(30.0))
HEAD_CIRC = HEAD_AF / cos30        # circumscribed dia of 22 A/F hex = 25.40
SOCK_CIRC = SOCKET_AF / cos30      # circumscribed dia of 8 A/F hex  =  9.238

Z_FLANGE_TOP = 0.0
Z_FLANGE_BOT = -FLANGE_T
Z_HEAD_TOP   = HEAD_H
Z_TIP        = Z_FLANGE_BOT - BODY_LEN
Z_WIRE       = Z_FLANGE_BOT - WIRE_DROP

# ---------------- 22 mm A/F hex head, 1 mm chamfered top edge ----------------
head = (cq.Workplane("XY")
        .polygon(6, HEAD_CIRC)
        .extrude(HEAD_H)
        .faces(">Z").edges().chamfer(CHAM))

# ---------------- 2 mm sealing flange ----------------
flange = (cq.Workplane("XY")
          .workplane(offset=Z_FLANGE_BOT)
          .circle(FLANGE_D / 2)
          .extrude(FLANGE_T))

# ---------------- tapered threaded body (NPT 1:16), 1 mm entry chamfer ------
body = (cq.Workplane("XY")
        .workplane(offset=Z_FLANGE_BOT)
        .circle(BODY_D_TOP / 2)
        .workplane(offset=-BODY_LEN)
        .circle(BODY_D_TIP / 2)
        .loft()
        .faces("<Z").edges().chamfer(CHAM))

plug = head.union(flange).union(body)

# ---------------- 4 mm cross hole for safety wire ----------------
wire_tool = cq.Workplane(obj=cq.Solid.makeCylinder(
    WIRE_D / 2, 60.0, cq.Vector(0, -30.0, Z_WIRE), cq.Vector(0, 1, 0)))
plug = plug.cut(wire_tool)

# ---------------- 5 mm deep 8 mm A/F hex socket in the head ----------------
socket_tool = (cq.Workplane("XY")
               .workplane(offset=Z_HEAD_TOP - SOCKET_DEP)
               .polygon(6, SOCK_CIRC)
               .extrude(SOCKET_DEP + 1.0))
plug = plug.cut(socket_tool)

result = plug