import math
import cadquery as cq

# ---------------- design parameters ----------------
W       = 350.0                 # overall width
FACE_L  = 250.0                 # face length along the slope
FACE_T  = 6.0                   # face thickness
TILT    = math.radians(30.0)    # lean back from vertical
LEDGE_D = 30.0                  # bottom ledge depth
LEDGE_H = 15.0                  # bottom ledge height
LIP_L   = 20.0                  # top lip projection
LIP_T   = 6.0                   # top lip thickness
ARM_T   = 5.0                   # side arm thickness
ARM_L   = 40.0                  # side arm length along the face
ARM_D   = 12.0                  # side arm lip projection
R       = 4.0                   # main fillet radius
R_TIP   = 2.5                   # fillet at the thin top-lip tip
EMBED   = 2.0                   # arm root buried in the face

s, c = math.sin(TILT), math.cos(TILT)
d = (-s, c)      # unit vector up the slope   (y,z)
n = ( c, s)      # unit face normal, forward  (y,z)

def off(p, q, k=1.0):
    return (p[0] + k * q[0], p[1] + k * q[1])

# ---------------- main body: face + bottom ledge + top lip ----------------
P1 = (0.0, 0.0)                       # ledge back-bottom
P2 = (LEDGE_D, 0.0)                   # ledge front-bottom
P3 = (LEDGE_D, LEDGE_H)               # ledge front-top
fp0 = (FACE_T * n[0], FACE_T * n[1])  # point on the face front plane
t = (LEDGE_H - fp0[1]) / c
P4 = (fp0[0] - t * s, LEDGE_H)        # ledge top meets face front plane
I = off(P1, d, FACE_L)                # face top, back edge
E = off(I, n, FACE_T)                 # face top, front edge
H = off(E, d, -LIP_T)                 # top lip underside, at the face
G = off(H, n, LIP_L)                  # top lip tip, lower
F = off(E, n, LIP_L)                  # top lip tip, upper

body = (cq.Workplane("YZ")
        .polyline([P1, P2, P3, P4, H, G, F, I]).close()
        .extrude(W).translate((-W / 2.0, 0.0, 0.0)))

class At(cq.selectors.Selector):
    """select the width-wise edges whose midpoint sits at a given (y,z) corner"""
    def __init__(self, pts, tol=1.0):
        self.pts, self.tol = pts, tol
    def filter(self, objs):
        out = []
        for e in objs:
            ctr = e.Center()
            for p in self.pts:
                if abs(ctr.y - p[0]) < self.tol and abs(ctr.z - p[1]) < self.tol:
                    out.append(e)
                    break
        return out

body = body.edges(At([P1, P2, P3, P4, H, I])).fillet(R)
body = body.edges(At([G, F])).fillet(R_TIP)

# ---------------- side arms (5 mm thick, 40 mm long, 12 mm lip) ----------------
zb = LEDGE_H - 0.1
t2 = (zb - (fp0[1] - EMBED * n[1])) / c
A1 = (fp0[0] - EMBED * n[0] - t2 * s, zb)     # arm root, bottom
A2 = off(A1, d, ARM_L)                        # arm root, top
A3 = off(A2, n, ARM_D + EMBED)                # arm lip, top
A4 = off(A1, n, ARM_D + EMBED)                # arm lip, bottom

arm = (cq.Workplane("YZ")
       .polyline([A1, A2, A3, A4]).close()
       .extrude(ARM_T)
       .edges("|X").fillet(R))

right = arm.translate((W / 2.0 - ARM_T, 0.0, 0.0))
left = right.mirror("YZ")

# lay the flat back of the face on the print bed ("print flat"):
# rotating +60 deg about X brings the face back plane horizontal, all material above it
result = body.union(right).union(left).rotate((0, 0, 0), (1, 0, 0), 60.0)