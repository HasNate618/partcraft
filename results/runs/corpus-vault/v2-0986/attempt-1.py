import cadquery as cq

# ---------- parameters (mm) ----------
T        = 4.0      # plate thickness of the corner wrap
LEG      = 55.0     # leg length along each face
H        = 45.0     # overall height
D        = 28.0     # sleeve centre offset on both axes
ROD_R    = 7.5      # rod bore radius  -> holds a 15 mm rod
SLEEVE_R = 12.0     # sleeve outside radius -> 4.5 mm wall
WEB_W    = 8.0      # width of the connecting web
S0, S1   = 1.0, 34.0  # web extent measured along the corner diagonal
CORNER_R = 3.5      # outside corner rounding
SCREW_R  = 2.25     # 4.5 mm fastener clearance holes
SET_R    = 2.0      # 4 mm set-screw hole
R2 = 2 ** 0.5

# ---------- corner wrap: L shell hugging the two faces ----------
legA = (cq.Workplane("XY").box(T, LEG + T, H)
        .translate((-T / 2, (LEG - T) / 2, H / 2)))
legB = (cq.Workplane("XY").box(LEG + T, T, H)
        .translate(((LEG - T) / 2, -T / 2, H / 2)))

# ---------- web running out along the corner diagonal ----------
web = (cq.Workplane("XY").box(S1 - S0, WEB_W, H)
       .rotate((0, 0, 0), (0, 0, 1), 45)
       .translate((-(S0 + S1) / 2 / R2, -(S0 + S1) / 2 / R2, H / 2)))

# ---------- rod sleeve ----------
sleeve = cq.Workplane("XY").circle(SLEEVE_R).extrude(H).translate((-D, -D, 0))

body = legA.union(legB).union(web).union(sleeve)

# round the outside corner
corner = body.edges("|Z").filter(
    lambda e: abs(e.center().x + T) < 1e-6 and abs(e.center().y + T) < 1e-6)
if corner.objects():
    body = corner.fillet(CORNER_R)

# ---------- rod bore ----------
body = body.cut(cq.Workplane("XY").circle(ROD_R).extrude(H + 2).translate((-D, -D, -1)))

# ---------- fastener holes through the two legs ----------
holeA = (cq.Workplane("YZ").circle(SCREW_R).extrude(20.0)
         .translate((-8.0, LEG - 23.0, H / 2)))
holeB = (cq.Workplane("YZ").circle(SCREW_R).extrude(20.0)
         .rotate((0, 0, 0), (0, 0, 1), -90)
         .translate((LEG - 23.0, 8.0, H / 2)))
body = body.cut(holeA).cut(holeB)

# ---------- radial set-screw hole in the sleeve ----------
setc = (cq.Workplane("XY").circle(SET_R).extrude(30.0)
        .rotate((0, 0, 0), (0, 1, 0), -90)
        .rotate((0, 0, 0), (0, 0, 1), 45)
        .translate((-D, -D, H / 2)))
body = body.cut(setc)

result = body