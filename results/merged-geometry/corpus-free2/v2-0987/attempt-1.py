import cadquery as cq

# ---------------------------------------------------------------
# Bearing shoulder spacer
#   shaft bore            :  Ø10.0 through
#   bearing seat OD       :  Ø14.9 (slip fit in a 15 mm bore bearing)
#   shoulder (collar) OD  :  Ø20.0  -> inner ring seats on this face
#   shoulder thickness    :   3.0
#   overall height        :  12.0
#   relief undercut       :  Ø13.0 x 1.0 deep, so the bearing face
#                            lands flat on the shoulder, not on a corner
# ---------------------------------------------------------------

R_BORE   = 5.0     # Ø10 shaft bore
R_SEAT   = 7.45    # Ø14.9 bearing seat
R_SHLD   = 10.0    # Ø20.0 shoulder
R_GROOVE = 6.5     # Ø13.0 undercut
H_TOTAL  = 12.0
H_SHLD   = 3.0
H_GROOVE = 4.0     # top of undercut
CH_LEAD  = 0.8     # bearing lead-in chamfer at top of seat
CH_SH    = 0.5     # shoulder outer edge chamfer
CH_BORE  = 0.5     # bore lead-in chamfer

# revolved cross section (u = radius, v = height Z), CCW from bottom bore
profile = [
    (R_BORE,          CH_BORE),            # bore at bottom chamfer start
    (R_BORE + CH_BORE, 0.0),               # chamfer to bottom face
    (R_SHLD,          0.0),                # shoulder OD, bottom
    (R_SHLD,          H_SHLD - CH_SH),     # shoulder OD up
    (R_SHLD - CH_SH,  H_SHLD),             # chamfer onto the seat face
    (R_GROOVE,        H_SHLD),             # seat face inward to undercut
    (R_GROOVE,        H_GROOVE),           # undercut root, up 1.0
    (R_SEAT,          H_GROOVE),           # out to the bearing seat
    (R_SEAT,          H_TOTAL - CH_LEAD),  # seat up to lead-in chamfer
    (R_SEAT - CH_LEAD, H_TOTAL),           # lead-in chamfer
    (R_BORE,          H_TOTAL),            # top face to the bore
    (R_BORE,          CH_BORE),            # down the bore, close
]

result = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

result = result.clean()