import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 180.0   # overall width  (holds a wide cookbook open)
D        = 95.0    # body depth behind the front lip
H        = 150.0   # height of the back
LIP_T    = 12.0    # front lip thickness (front-to-back)
LIP_H    = 32.0    # front lip height -> catches the bottom of the covers
SLOPE_Z0 = 20.0    # height at which the sloped book face starts
T        = 5.0     # wall thickness of the shell
DZ       = 10.0    # vertical offset of the sloped plate underside

k = (H - SLOPE_Z0) / (D - LIP_T)          # slope rise per mm of depth

# ---------------- outer wedge body ----------------
# profile in XZ: bottom -> back -> sloped book face -> lip inner face -> lip top -> lip front
pts = [(0, 0), (D, 0), (D, H), (LIP_T, SLOPE_Z0), (LIP_T, LIP_H), (0, LIP_H)]
body = (cq.Workplane("XZ")
        .polyline(pts).close()
        .extrude(W)
        .translate((0, W / 2.0, 0)))

# ---------------- hollow it from the back (A-frame shell) ----------------
def zu(x):
    return SLOPE_Z0 + k * (x - LIP_T) - DZ

cpts = [(LIP_T, T), (D + 10.0, T), (D + 10.0, zu(D + 10.0)), (LIP_T, zu(LIP_T))]
cav = (cq.Workplane("XZ")
       .polyline(cpts).close()
       .extrude(W - 2.0 * T)
       .translate((0, (W - 2.0 * T) / 2.0, 0)))

result = body.cut(cav)

# ---------------- page-holder clips on the sloped face ----------------
L = ((D - LIP_T) ** 2 + (H - SLOPE_Z0) ** 2) ** 0.5
ux, uz = (D - LIP_T) / L, (H - SLOPE_Z0) / L     # up-slope direction
nx, nz = -uz, ux                                  # outward slope normal
s0 = 0.5 * L
ox, oz = LIP_T + s0 * ux, SLOPE_Z0 + s0 * uz      # point on the slope surface

def local_plane(z0):
    px, pz = ox + z0 * nx, oz + z0 * nz
    return cq.Plane(origin=(px, 0.0, pz),
                    xDir=(ux, 0.0, uz),
                    normal=(nx, 0.0, nz))

def slab(x0, x1, y0, y1, z0, z1):
    """block built in a local frame lying on the sloped face"""
    return (cq.Workplane(local_plane(z0))
            .center((x0 + x1) / 2.0, (y0 + y1) / 2.0)
            .rect(abs(x1 - x0), abs(y1 - y0))
            .extrude(z1 - z0))

def disc(yc, r, z0, z1):
    """rounded finger tip, lying parallel to the sloped face"""
    return (cq.Workplane(local_plane(z0))
            .center(0.0, yc)
            .circle(r)
            .extrude(z1 - z0))

y_out = W / 2.0 - T + 3.0      # pad outer edge, bites into the side wall
y_in  = y_out - 18.0           # pad inner edge
pieces = []
for sgn in (1, -1):
    # mounting pad sitting on the slope
    ya, yb = sgn * y_out, sgn * y_in
    pieces.append(slab(-19, 19, min(ya, yb), max(ya, yb), -4, 9))
    # finger reaching in over the pages, 3 mm clear of the paper
    fa, fb = sgn * (y_out - 15.0), sgn * (y_out - 40.0)
    pieces.append(slab(-13, 13, min(fa, fb), max(fa, fb), 3, 8))
    pieces.append(disc(sgn * (y_out - 40.0), 13.0, 3, 8))

solid = result.val()
for p in pieces:
    solid = solid.fuse(p.val())

result = cq.Workplane(obj=solid)