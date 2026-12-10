import cadquery as cq

# ---------------------------------------------------------------
# Bearing shoulder spacer
#   shaft bore            :  Ø10.0 through
#   bearing seat OD       :  Ø14.9 (slip fit in a 15 mm bore bearing)
#   shoulder (collar) OD  :  Ø20.0  -> inner ring seats on this face
#   shoulder thickness    :   3.0
#   overall height        :  12.0
#   relief undercut       :  Ø13.0 x 1.0 deep so the bearing face
#                            lands flat on the shoulder
# ---------------------------------------------------------------

R_BORE   = 5.0     # Ø10 shaft bore
R_SEAT   = 7.45    # Ø14.9 bearing seat
R_SHLD   = 10.0    # Ø20.0 shoulder
R_GROOVE = 6.5     # Ø13.0 undercut
H_TOTAL  = 12.0
H_SHLD   = 3.0
H_GROOVE = 4.0
CH_LEAD  = 0.8
CH_SH    = 0.5
CH_BORE  = 0.5

# profile in the XY plane: x = radius, y = axial height
profile = [
    (R_BORE,           CH_BORE),
    (R_BORE + CH_BORE, 0.0),
    (R_SHLD,           0.0),
    (R_SHLD,           H_SHLD - CH_SH),
    (R_SHLD - CH_SH,   H_SHLD),
    (R_GROOVE,         H_SHLD),
    (R_GROOVE,         H_GROOVE),
    (R_SEAT,           H_GROOVE),
    (R_SEAT,           H_TOTAL - CH_LEAD),
    (R_SEAT - CH_LEAD, H_TOTAL),
    (R_BORE,           H_TOTAL),
    (R_BORE,           CH_BORE),
]

result = (
    cq.Workplane("XY")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
    .rotate((0, 0, 0), (1, 0, 0), 90)
    .clean()
)