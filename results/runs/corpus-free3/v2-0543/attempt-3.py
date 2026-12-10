import cadquery as cq
import math

# ---- parameters (mm) -------------------------------------------------
W       = 280.0            # width, along X
D       = 200.0            # depth of the table footprint, along Y
H       = 60.0             # height of the wedge base at its rear edge
T       = 5.0              # sheet thickness (back plate and ledge)
L       = 300.0            # back plate length along its 75 deg slope
ANG     = math.radians(75.0)
LEDGE_D = 10.0             # clear shelf depth in front of the plate

ux, uz = math.cos(ANG), math.sin(ANG)    # direction up the plate (y, z)
nx, nz = math.sin(ANG), -math.cos(ANG)   # plate thickness direction

A = (D / 2.0, H)                          # plate front face crosses rear top edge

def y_front(z):
    return A[0] + ux * (z - A[1]) / uz

def y_back(z, inset=0.0):
    return y_front(z) + (nx * T) - inset

def prism(pts):
    return (cq.Workplane("YZ").polyline(pts).close()
            .extrude(W).translate((-W / 2.0, 0, 0)))

# ---- 1. wedge base: flat bottom, vertical rear face, sloped top ------
base = prism([(-D / 2.0, 0.0), (D / 2.0, 0.0), (D / 2.0, H)])

# ---- 2. back plate, 5 mm thick, 75 deg, lower end buried in the base -
emb = 32.0
p1 = (A[0] - ux * emb, A[1] - uz * emb)          # front face, buried
p2 = (A[0] + ux * L, A[1] + uz * L)              # front face, top
plate_pts = [p1, p2,
             (p2[0] + nx * T, p2[1] + nz * T),
             (p1[0] + nx * T, p1[1] + nz * T)]
plate = prism(plate_pts)

# ---- 3. 10 mm ledge for the book, blended into base and plate --------
z_top = 70.0
z_bot = 45.0
y_lip = y_front(z_top) - LEDGE_D
ledge_pts = [(y_lip, z_bot), (y_back(z_bot, 0.4), z_bot),
             (y_back(z_top, 0.4), z_top), (y_lip, z_top)]
ledge = prism(ledge_pts)

result = base.union(plate).union(ledge)

bb = result.val().BoundingBox()
print("solids:", len(result.solids().vals()))
print("bbox: %.1f x %.1f x %.1f" % (bb.xlen, bb.ylen, bb.zlen))
print("lip clear depth:", y_front(z_top) - y_lip)