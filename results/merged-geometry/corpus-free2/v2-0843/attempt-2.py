import cadquery as cq

# ---------------- parameters (mm) ----------------
OD       = 45.0                 # wheel diameter
R        = OD / 2.0             # 22.5
BORE     = 8.0                  # axle bore
WEB_T    = 6.0                  # web (disc) thickness
RIM_T    = 10.0                 # overall rim width = flange 3 + groove 4 + flange 3
GROOVE_W = 4.0                  # rope groove width
GROOVE_D = 3.0                  # rope groove depth
HUB_R    = 16.0                 # web outer radius (side relief boundary)

EYE_Y    = 44.5                 # eye centre height (top of part = 22.5+30)
EYE_OD   = 16.0                 # eye outside dia  (10 + 2*3 walls)
EYE_HOLE = 10.0                 # eye hole dia
NECK_T   = WEB_T                # shank thickness

# ---------------- wheel blank ----------------
wheel = (cq.Workplane("XY")
         .workplane(offset=-RIM_T / 2.0)
         .circle(R)
         .extrude(RIM_T))

# ---------------- eye ring ----------------
eye = (cq.Workplane("XY")
       .workplane(offset=-NECK_T / 2.0)
       .center(0, EYE_Y)
       .circle(EYE_OD / 2.0)
       .extrude(NECK_T))

# ---------------- tapered shank ----------------
neck = (cq.Workplane("XY")
        .workplane(offset=-NECK_T / 2.0)
        .polyline([(-7, 15), (7, 15), (3.5, 38), (-3.5, 38)])
        .close()
        .extrude(NECK_T))

body = wheel.union(eye).union(neck)

# ---------------- bore + eye hole ----------------
body = body.cut(cq.Workplane("XY").workplane(offset=-15)
                .circle(BORE / 2.0).extrude(30))
body = body.cut(cq.Workplane("XY").workplane(offset=-15).center(0, EYE_Y)
                .circle(EYE_HOLE / 2.0).extrude(30))

# ---------------- circular rope groove ----------------
a  = GROOVE_W / 2.0
Rg = (GROOVE_D * GROOVE_D + a * a) / (2.0 * GROOVE_D)   # arc radius -> 4 wide, 3 deep
Rc = R - GROOVE_D + Rg                                  # arc centre radius
groove = (cq.Workplane("XZ")
          .moveTo(Rc, 0)
          .circle(Rg)
          .revolve(360, (0, -10), (0, 10)))
body = body.cut(groove)

# ---------------- side relief -> 6 mm web ----------------
rec_h = (RIM_T - WEB_T) / 2.0                            # 2 mm each face
body = body.cut(cq.Workplane("XY").workplane(offset=WEB_T / 2.0)
                .circle(HUB_R).extrude(rec_h))
body = body.cut(cq.Workplane("XY").workplane(offset=-RIM_T / 2.0)
                .circle(HUB_R).extrude(rec_h))

# soften the shank-to-wheel junction (concave vertical edges)
try:
    junc = body.edges(cq.selectors.BoxSelector((-7.0, 20.0, -3.5), (-5.0, 23.5, 3.5))) \
                .edges(cq.selectors.BoxSelector((5.0, 20.0, -3.5), (7.0, 23.5, 3.5)))
    body = body.fillet(2.0, junc.vals())
except Exception:
    pass

result = body