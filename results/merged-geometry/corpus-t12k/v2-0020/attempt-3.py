import cadquery as cq
import math

# ---------- parameters (mm) ----------
L, W   = 130.0, 90.0      # footprint  (X = depth, front at -X)
r_out  = 16.0             # plan-view corner radius
t      = 3.2              # wall thickness
H_back, H_front = 58.0, 30.0   # rim height at back / front
m      = (H_back - H_front) / L          # rim slope
z_rim_mid  = (H_back + H_front) / 2.0    # 44
z_deck_mid = z_rim_mid - 19.0            # 25  (deck 19 mm below rim, parallel to it)
ang    = math.degrees(math.atan(m))      # 12.16 deg

def nrm(v):
    l = math.sqrt(sum(c * c for c in v))
    return tuple(c / l for c in v)

# half space ABOVE the plane  z = z0 + m*x   (big rotated box)
def above(z0):
    return (cq.Workplane("XY")
            .box(600, 500, 500, centered=(True, True, False))
            .rotate((0, 0, 0), (0, 1, 0), -ang)
            .translate((0, 0, z0)))

# ---------- body: rounded prism, slanted rim ----------
body = (cq.Workplane("XY").rect(L, W).extrude(H_back)
        .edges("|Z").fillet(r_out))
body = body.cut(above(z_rim_mid))

# ---------- cavity: inner prism, floor = inclined deck ----------
inner = (cq.Workplane("XY").rect(L - 2 * t, W - 2 * t).extrude(H_back + 20)
         .edges("|Z").fillet(r_out - t))
cavity = inner.intersect(above(z_deck_mid))
body = body.cut(cavity)

# ---------- drying ribs on the inclined deck ----------
nx, ny, nz = nrm((-m, 0.0, 1.0))        # deck normal
deck_pl = cq.Plane(origin=(-nx, 0.0, z_deck_mid - nz),   # 1 mm below deck face
                   xDir=nrm((1.0, 0.0, m)), normal=(nx, 0.0, nz))
ribs = (cq.Workplane(deck_pl)
        .pushPoints([(0, -36), (0, -12), (0, 12), (0, 36)])
        .rect(110, 5)
        .extrude(5.0))                  # -1 .. +4 relative to deck
body = body.union(ribs)

# ---------- spillway notch through the front wall ----------
notch = (cq.Workplane("XY").box(15, 44, 34, centered=(True, True, False))
         .translate((-62.5, 0, 11)))
body = body.cut(notch)

# ---------- drip spout tongue ----------
spout = (cq.Workplane("XY").box(7.5, 44, 3.1, centered=(True, True, False))
         .translate((-68.25, 0, 7.5)))
body = body.union(spout)

result = body