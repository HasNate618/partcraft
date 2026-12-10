import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BAND_W, BAND_T = 34.0, 9.0      # arm width (Y) / thickness (in XZ profile)
R_C, CZ, TH1   = 60.0, 72.0, 60.0   # arm centreline radius, centre height, sweep angle
EDGE_R         = 3.0            # rounding of arm long edges

PLATE_T        = 7.0            # back plate thickness (X)
PLATE_W        = BAND_W         # back plate width (Y) = arm width -> prints flat on its side
PLATE_Z0, PLATE_Z1, PLATE_R = -20.0, 40.0, 12.0

SCREW_D, CSK_D, CSK_DEPTH = 4.5, 9.0, 2.6
SCREW_Z = (-12.0, 32.0)

def arc_pt(radius, deg):
    a = math.radians(deg)
    return (radius * math.sin(a), CZ - radius * math.cos(a))

Ro, Ri = R_C + BAND_T / 2, R_C - BAND_T / 2

# --- arm profile in the XZ plane: outer arc, rounded tip cap, inner arc, flat at the wall ---
o0, o1, o2 = arc_pt(Ro, 0.0), arc_pt(Ro, TH1 / 2), arc_pt(Ro, TH1)
i0, i1, i2 = arc_pt(Ri, 0.0), arc_pt(Ri, TH1 / 2), arc_pt(Ri, TH1)
capc = arc_pt(R_C, TH1)
ang = math.radians(TH1)
capm = (capc[0] + BAND_T / 2 * math.cos(ang), capc[1] + BAND_T / 2 * math.sin(ang))

band = (cq.Workplane("XZ")
        .moveTo(*o0)
        .threePointArc(o1, o2)
        .threePointArc(capm, i2)
        .threePointArc(i1, i0)
        .close()
        .extrude(BAND_W / 2, both=True))

# round the two long side rims of the band
side_sel = cq.selectors.SumSelector(
    cq.selectors.DirectionMinMaxSelector(cq.Vector(0, 1, 0), True),
    cq.selectors.DirectionMinMaxSelector(cq.Vector(0, 1, 0), False))
band = band.edges(side_sel).fillet(EDGE_R)

# --- back plate ---
plate = (cq.Workplane("YZ")
         .center(0, (PLATE_Z0 + PLATE_Z1) / 2)
         .rect(PLATE_W, PLATE_Z1 - PLATE_Z0)
         .extrude(PLATE_T))
plate = plate.edges("|X").fillet(PLATE_R)

# --- screw holes with countersinks ---
for z in SCREW_Z:
    plate = plate.cut(cq.Workplane("YZ").center(0, z).circle(SCREW_D / 2).extrude(PLATE_T + 2))
    plate = plate.cut(cq.Workplane(obj=cq.Solid.makeCone(
        CSK_D / 2, SCREW_D / 2, CSK_DEPTH,
        pnt=cq.Vector(PLATE_T, 0, z), dir=cq.Vector(-1, 0, 0))))

result = plate.union(band)