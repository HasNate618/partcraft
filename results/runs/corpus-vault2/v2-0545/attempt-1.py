import cadquery as cq

# ---- parameters (mm) -------------------------------------------------
PT   = 5.0     # plate thickness (all plates)
PH   = 130.0   # vertical plate height
BD   = 90.0    # base depth (foot under the books)
BT   = 5.0     # base plate thickness
W    = 90.0    # plate / base width (front-to-back on the shelf)
BL   = 200.0   # joining bar length
BTK  = 8.0     # joining bar thickness (Z)
BW   = 30.0    # joining bar width (Y)
OV   = 10.0    # bar overlap into each base (ensures a solid welded joint)

gap  = BL - 2.0 * OV          # clear gap between the two bases = 180
L2   = 2.0 * BD + gap         # overall length = 360

def bookend(x0, plate_at_far_end):
    """One L-shaped bookend: 90x90 base plate + 5 mm vertical plate."""
    base = (cq.Workplane("XY")
            .box(BD, W, BT, centered=(False, False, False))
            .translate((x0, 0, 0)))
    px = x0 + (BD - PT if plate_at_far_end else 0.0)
    plate = (cq.Workplane("XY")
             .box(PT, W, PH, centered=(False, False, False))
             .translate((px, 0, 0)))
    return base.union(plate)

left  = bookend(0.0, False)          # plate at outer (left) end
right = bookend(L2 - BD, True)       # plate at outer (right) end

# joining bar: 200 long, 8 thick, laid on the shelf, centred across the depth,
# overlapping 10 mm into each base so the whole thing is one welded solid
bar = (cq.Workplane("XY")
       .box(BL, BW, BTK, centered=(False, False, False))
       .translate((BD - OV, (W - BW) / 2.0, 0)))

result = left.union(right).union(bar)

result = result.clean()