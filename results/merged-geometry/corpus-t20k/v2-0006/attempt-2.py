import cadquery as cq

# --- parameters -------------------------------------------------------
L       = 100.0   # length (back -> nose)
W_BACK  = 45.0    # width at the back (tall end)
W_NOSE  = 8.0     # width at the nose
H_BACK  = 30.0    # height at the back
H_NOSE  = 4.0     # height at the nose (thin lip that slips under the door)

# --- side profile: right-triangle-ish wedge, extruded across the width
side = (
    cq.Workplane("XZ")
    .polyline([(0, 0), (L, 0), (L, H_NOSE), (0, H_BACK)])
    .close()
    .extrude(W_BACK / 2, both=True)
)

# --- plan profile: trapezoid, 45 at back -> 8 at nose
plan = (
    cq.Workplane("XY")
    .polyline([(0, -W_BACK / 2), (L, -W_NOSE / 2), (L, W_NOSE / 2), (0, W_BACK / 2)])
    .close()
    .extrude(H_BACK)
)

# --- intersection gives the double-tapered wedge ----------------------
wedge = side.intersect(plan)

# --- 20 mm wide rubber-grip recess underneath (3 mm deep) -------------
recess = (
    cq.Workplane("XY")
    .box(45.0, 20.0, 8.0, centered=(False, True, False))
    .translate((8.0, 0.0, -5.0))          # spans z = -5 .. +3  -> 3 mm deep
)
wedge = wedge.cut(recess)

# --- 6 mm lanyard hole through the width, near the tall back ----------
lanyard = (
    cq.Workplane("XZ")
    .moveTo(15.0, 20.0)
    .circle(3.0)
    .extrude(W_BACK, both=True)
)
wedge = wedge.cut(lanyard)

# --- soften the sharp lip at the nose --------------------------------
nose_edge = wedge.edges(
    cq.selectors.BoxSelector((L - 0.5, -W_NOSE, -1), (L + 0.5, W_NOSE, H_NOSE + 0.5))
)
try:
    wedge = wedge.edges(nose_edge.vals()).fillet(1.0)
except Exception:
    pass

result = wedge.clean()

print(result.val().isValid())
print(result.val().BoundingBox())