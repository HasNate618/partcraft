import cadquery as cq
import math

# ---------- 1" NPT drain plug parameters ----------
PITCH    = 2.2091          # 11.5 TPI
BODY_L   = 20.0            # threaded body length
R_SMALL  = 15.990          # major radius, small (lead-in) end
R_LARGE  = 16.615          # major radius, large end (1:16 taper)
TAPER    = (R_LARGE - R_SMALL) / BODY_L
H_T      = 1.4             # thread height
FLANK    = math.tan(math.radians(30.0))
EMB      = 0.6             # radial embedding of rib into core

FLANGE_R = 18.0
FLANGE_T = 3.0
HEAD_AF  = 26.0
HEAD_H   = 10.0
SOCK_AF  = 14.0
SOCK_D   = 6.0
BORE_R   = 5.0

Z_FLANGE = BODY_L
Z_HEAD   = BODY_L + FLANGE_T
Z_TOP    = Z_HEAD + HEAD_H


def hex_pts(af):
    R = af / math.sqrt(3.0)
    return [(R * math.cos(math.radians(60 * i)), R * math.sin(math.radians(60 * i)))
            for i in range(6)]


# core cone = thread root envelope
core = cq.Solid.makeCone(R_SMALL - H_T, R_LARGE - H_T, BODY_L)

# flange under the head
flange = cq.Solid.makeCylinder(FLANGE_R, FLANGE_T, cq.Vector(0, 0, Z_FLANGE))

# 26 mm across-flats hex head
head = (cq.Workplane("XY").polyline(hex_pts(HEAD_AF)).close()
        .extrude(HEAD_H).translate((0, 0, Z_HEAD)).val())

# conical helix path at the crest
n_per_turn = 24
segs = int(round(BODY_L / PITCH * n_per_turn))
pts = []
for i in range(segs + 1):
    z = BODY_L * i / segs
    r = R_SMALL + TAPER * z
    a = 2.0 * math.pi * z / PITCH
    pts.append(cq.Vector(r * math.cos(a), r * math.sin(a), z))
path = cq.Wire.assembleEdges([cq.Edge.makeSpline(pts)])

# trapezoidal 60 deg thread profile (radial, axial)
half = PITCH / 2.0
c_half = half - H_T * FLANK
prof = [(R_SMALL - H_T - EMB, -half - EMB * FLANK),
        (R_SMALL - H_T - EMB,  half + EMB * FLANK),
        (R_SMALL,              c_half),
        (R_SMALL,             -c_half)]

thread = (cq.Workplane("XZ").polyline(prof).close()
          .sweep(path, isFrenet=True, makeSolid=True).val())

body = core.fuse(flange).fuse(head).fuse(thread)

# trim the thread lead-in flush with the seating end face
body = body.cut(cq.Solid.makeBox(120, 120, 30, cq.Vector(-60, -60, -30)))

# hollow centre
body = body.cut(cq.Solid.makeCylinder(BORE_R, Z_TOP + 2, cq.Vector(0, 0, -1)))

# 6 mm deep Allen socket
socket = (cq.Workplane("XY").polyline(hex_pts(SOCK_AF)).close()
          .extrude(SOCK_D + 1).translate((0, 0, Z_TOP - SOCK_D)).val())
body = body.cut(socket)

result = cq.Workplane("XY").add(body)