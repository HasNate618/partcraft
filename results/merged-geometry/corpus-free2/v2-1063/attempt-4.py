import cadquery as cq
import math

# ---------------- 1/2-14 NPT parameters ----------------
PITCH   = 1.8143          # 14 TPI
TAPER   = 1.0 / 16.0      # diametral taper
D_MAJOR = 21.34           # major dia at the head end of the thread
L_BODY  = 22.0
TH_H    = 0.8 * PITCH     # thread height 1.451
T30     = math.tan(math.radians(30.0))
ROOT_H  = 0.0345          # half width of root flat
SURF_H  = ROOT_H + TH_H * T30   # groove half width at crest level
OUT     = 0.08            # cutter overshoot outside the cone

HEAD_AF = 32.0
HEAD_H  = 12.0
SOCK_AF = 10.0
SOCK_D  = 4.0
Z0      = HEAD_H          # thread body starts here

def r_maj(t):
    return D_MAJOR / 2.0 - TAPER * t / 2.0

def r_root(t):
    return r_maj(t) - TH_H

def hex_pts(af):
    rc = (af / 2.0) / math.cos(math.radians(30.0))
    return [(rc * math.cos(math.radians(60 * i)), rc * math.sin(math.radians(60 * i)))
            for i in range(6)]

# ---------------- hex head (bottom, on the build plate) ----------------
head = (cq.Workplane("XY")
        .polyline(hex_pts(HEAD_AF)).close()
        .extrude(HEAD_H)
        .edges(">Z").chamfer(0.8))
head_s = head.val()

# ---------------- Allen socket ----------------
socket_s = cq.Workplane("XY").polyline(hex_pts(SOCK_AF)).close().extrude(SOCK_D).val()
head_s = head_s.cut(socket_s)

# ---------------- tapered thread body ----------------
body = cq.Solid.makeCone(r_maj(0.0), r_maj(L_BODY), L_BODY,
                         cq.Vector(0, 0, Z0), cq.Vector(0, 0, 1))

# helical (tapered) path for the thread groove
n = 96
pts = []
for i in range(n + 1):
    t = L_BODY * i / n
    a = 2.0 * math.pi * t / PITCH
    rr = r_root(t)
    pts.append(cq.Vector(rr * math.cos(a), rr * math.sin(a), Z0 + t))
path = cq.Wire.assembleEdges([cq.Edge.makeSpline(pts)])

# cutting profile placed exactly normal to the path start
T = cq.Vector(-TAPER * 0.5, r_root(0.0) * 2.0 * math.pi / PITCH, 1.0).normalized()
ZX = cq.Vector(0, 0, 1)
XA = (ZX - T * ZX.dot(T)).normalized()
pl = cq.Plane(origin=cq.Vector(r_root(0.0), 0, Z0), xDir=XA, normal=T)
prof_wp = (cq.Workplane(pl)
           .polyline([(-ROOT_H, 0.0), (-SURF_H, TH_H), (-SURF_H, TH_H + OUT),
                      (SURF_H, TH_H + OUT), (SURF_H, TH_H), (ROOT_H, 0.0)])
           .close())

groove = prof_wp.sweep(path, makeSolid=True, isFrenet=False).val()
_gb = groove.BoundingBox()
assert _gb.xlen > 21.2 and _gb.ylen > 21.2, f"thread sweep misplaced: {_gb.xlen} {_gb.ylen} z {_gb.zlen}"
body = body.cut(groove)

# ---------------- chamfered lead-in at the small end ----------------
ztip   = Z0 + L_BODY
ch_len = 1.65
zs     = ztip - ch_len
rs     = r_maj(L_BODY - ch_len)
ring = (cq.Workplane("XZ")
        .polyline([(rs, zs), (12.5, zs), (12.5, ztip + 0.5), (rs - ch_len - 0.5, ztip + 0.5)])
        .close().revolve(360, (0, 0, 0), (0, 1, 0)).val())
body = body.cut(ring)

# ---------------- assembly ----------------
plug = body.fuse(head_s).clean()
result = plug