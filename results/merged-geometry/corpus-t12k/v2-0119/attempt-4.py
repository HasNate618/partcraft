import cadquery as cq

# Tap saddle cloth hanger
# Printed flat (plate lies in XY, thickness T along Z).
# In use the part is turned so the cradle bore is horizontal and slips down
# over a horizontal tap spout (~22 mm dia); the cloth rail hangs below it.

T = 10.0        # plate thickness (width of the cradle wrap along the spout)
BORE_R = 12.25  # cradle bore radius -> 24.5 mm bore: fits ~20-24 mm spouts
OUT_R = 17.5    # cradle outer radius (5.25 mm wall)


def slab(w, h, cx, cy):
    """Flat plate piece, w x h in XY, thickness T in Z."""
    return cq.Workplane("XY").box(w, h, T).translate((cx, cy, T / 2.0))


# --- cradle that rests over the tap spout -------------------------------
ring = cq.Workplane("XY").circle(OUT_R).extrude(T)
ring = ring.cut(cq.Workplane("XY").circle(BORE_R).extrude(T))
# mouth at the top: 25 mm slot with a flared lead-in so the spout drops in,
# leaving ~160 deg of wrap under the tube
ring = ring.cut(slab(25.0, 45.0, 0.0, 20.5))    # y from -2.0 upward
ring = ring.cut(slab(37.0, 45.0, 0.0, 24.5))    # flared lead-in above y = +2.0

# --- arm hanging below the cradle --------------------------------------
arm = slab(16.0, 63.0, 0.0, -44.5)             # y from -76.0 to -13.0

# --- cloth rail: rounded bar with two retaining pins --------------------
bar = slab(80.0, 12.0, 0.0, -80.0)             # y from -86.0 to -74.0
bar = bar.edges("|Z").fillet(5.8)

pin_l = cq.Workplane("XY").circle(2.5).extrude(T).translate((-26.0, -72.0, 0.0))
pin_r = cq.Workplane("XY").circle(2.5).extrude(T).translate((26.0, -72.0, 0.0))

result = (
    ring.union(arm)
        .union(bar)
        .union(pin_l)
        .union(pin_r)
        .clean()
)