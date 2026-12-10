import cadquery as cq

# ---- parameters (mm) -------------------------------------------------
BAR_L  = 200.0   # joining bar length (X) - runs under the books
BAR_W  = 90.0    # joining bar width  (Y) - full base depth
BAR_T  = 8.0     # joining bar thickness (Z)

BASE_D = 90.0    # base depth of each bookend (X, extends under the books)
BASE_T = 5.0     # base plate thickness (Z)
W      = 90.0    # depth of the bookends (Y)

PLATE_T = 5.0    # vertical plate thickness (X)
PLATE_H = 130.0  # vertical plate height (Z)

# ---- bottom joining bar ---------------------------------------------
bar = (cq.Workplane("XY")
       .box(BAR_L, BAR_W, BAR_T, centered=(False, False, False)))

# ---- two L-shaped bookends standing on the bar ----------------------
def bookend(x0, plate_at_far_end):
    base = (cq.Workplane("XY")
            .box(BASE_D, W, BASE_T, centered=(False, False, False))
            .translate((x0, 0, BAR_T)))
    px = x0 + (BASE_D - PLATE_T if plate_at_far_end else 0.0)
    plate = (cq.Workplane("XY")
             .box(PLATE_T, W, PLATE_H, centered=(False, False, False))
             .translate((px, 0, BAR_T)))
    return base.union(plate)

left  = bookend(0.0, False)              # plate at the outer left end
right = bookend(BAR_L - BASE_D, True)    # plate at the outer right end

result = bar.union(left).union(right).clean()