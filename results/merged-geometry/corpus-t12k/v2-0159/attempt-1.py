import cadquery as cq

# ---- dimensions (mm) ----
R_OUT = 47.5          # 95 mm outer diameter
R_IN = 44.5           # rim inner wall (3 mm rim width)
BASE_H = 6.0          # base thickness
TOP = 10.0            # 6 mm base + 4 mm rim
FOOT_R = 42.5         # underside recess: 85 mm dia -> 5 mm contact ring
RECESS_Z = 1.0        # recess depth from underside
GR_IN = 34.0          # groove at 70 mm dia, 2 mm wide -> r 34..36
GR_OUT = 36.0
GR_D = 4.5            # groove floor (1.5 mm deep)

# ---- closed cross-section in the radial/vertical plane, as (r, z) ----
pts = [
    (0.0, RECESS_Z),
    (FOOT_R, RECESS_Z),
    (FOOT_R, 0.0),
    (R_OUT, 0.0),
    (R_OUT, TOP),
    (R_IN, TOP),
    (R_IN, BASE_H),
    (GR_OUT, BASE_H),
    (GR_OUT, GR_D),
    (GR_IN, GR_D),
    (GR_IN, BASE_H),
    (0.0, BASE_H),
]

wp = cq.Workplane("XZ").moveTo(*pts[0])
for p in pts[1:]:
    wp = wp.lineTo(*p)
wp = wp.close()


def vsel(r, z, s=0.2):
    """Select exactly one sketch vertex (sketch sits at y = 0)."""
    return cq.selectors.BoxSelector((r - s, -1.0, z - s), (r + s, 1.0, z + s))


# no sharp edges: round every sketch corner (radius limited by 1 mm recess wall
# and 3 mm rim top so neighbouring fillets never overlap)
fillets = [
    (FOOT_R, 0.0, 0.45),        # foot outer edge (bottom)
    (FOOT_R, RECESS_Z, 0.45),   # recess ceiling corner
    (R_OUT, 0.0, 1.2),          # outer bottom edge
    (R_OUT, TOP, 1.2),          # outer rim top edge
    (R_IN, TOP, 0.8),           # inner rim top edge
    (R_IN, BASE_H, 2.0),        # rim root / floor fillet
    (GR_OUT, BASE_H, 0.4),      # groove outer lip
    (GR_OUT, GR_D, 0.4),        # groove outer floor
    (GR_IN, GR_D, 0.4),         # groove inner floor
    (GR_IN, BASE_H, 0.4),       # groove inner lip
]

for r, z, rad in fillets:
    wp = wp.vertices(vsel(r, z)).fillet(rad)

result = wp.revolve(360, (0, 0, 0), (0, 0, 1))