import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
PLATE_W, PLATE_H, PLATE_T = 60.0, 80.0, 6.0   # wall plate, back face sits on the wall / print bed
CORNER_R, EDGE_R = 8.0, 1.2
HOLE_D, HOLE_Y = 4.5, 30.0                    # wood-screw holes, 60 mm apart
CSK_D, CSK_DEPTH = 9.0, 2.25                  # 90 deg countersink on the wall face
PRONG_D, PRONG_L = 10.0, 55.0                 # glove prongs
PRONG_X, PRONG_Y = 15.0, -14.0                # 30 mm apart, a bit below plate centre
TILT_DEG = 40.0                               # from plate normal (= 50 deg above horizontal)
TIP_R = 6.0
BASE_FILLET = 2.5

# ---------------- wall plate ----------------
plate = (cq.Workplane("XY")
         .rect(PLATE_W, PLATE_H)
         .extrude(PLATE_T)
         .edges("|Z").fillet(CORNER_R)
         .edges(">Z").fillet(EDGE_R))

# ---------------- screw holes + countersinks ----------------
pts = [(0.0, HOLE_Y), (0.0, -HOLE_Y)]
holes = cq.Workplane("XY").pushPoints(pts).circle(HOLE_D / 2).extrude(PLATE_T + 2)
for hx, hy in pts:
    holes = holes.union(cq.Solid.makeCone(CSK_D / 2, HOLE_D / 2, CSK_DEPTH,
                                          cq.Vector(hx, hy, 0.0), cq.Vector(0, 0, 1)))
plate = plate.cut(holes)

# ---------------- prongs ----------------
ang = math.radians(TILT_DEG)
d = cq.Vector(0.0, math.sin(ang), math.cos(ang))
below = cq.Workplane("XY").box(400, 400, 200).translate((0, 0, -100))  # z <= 0 half space

prongs = []
for px in (PRONG_X, -PRONG_X):
    A = cq.Vector(px, PRONG_Y, PLATE_T)          # axis crosses the plate front face here
    t_back = (PLATE_T + 12.0) / math.cos(ang)    # start well behind the plate
    rod = cq.Solid.makeCylinder(PRONG_D / 2, t_back + PRONG_L, A - d * t_back, d)
    ball = cq.Solid.makeSphere(TIP_R, A + d * PRONG_L)
    prongs.append(rod.fuse(ball).cut(below.val()))   # trim flush with the wall face

result = plate
for p in prongs:
    result = result.union(p)

# ---------------- fillet prong roots into the plate ----------------
for px in (PRONG_X, -PRONG_X):
    sel = cq.selectors.BoxSelector((px - 6.5, PRONG_Y - 9.0, PLATE_T - 0.8),
                                   (px + 6.5, PRONG_Y + 7.0, PLATE_T + 0.8))
    result = result.edges(sel).fillet(BASE_FILLET)