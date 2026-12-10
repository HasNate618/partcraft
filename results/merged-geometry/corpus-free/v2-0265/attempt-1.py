import cadquery as cq

# ---------------------------------------------------------------
# Pen pot: 80 mm OD (stepped plinth) x 105 mm tall, 2.5 mm walls,
# 3 mm floor, 15 mm dia x 40 mm deep finger recess from the base,
# 5 mm thick rim at the top.  Printed upright, open end up.
# ---------------------------------------------------------------

# ---------- outer silhouette (solid of revolution) ----------
outer_profile = [
    (0.0, 0.0),
    (38.5, 0.0),     # bottom face, 1.5 mm edge break
    (40.0, 1.5),
    (40.0, 8.0),     # stepped plinth, 80 mm dia x 8 mm
    (37.0, 8.0),     # step in to 74 mm body
    (37.0, 104.0),
    (36.0, 105.0),   # top edge break
    (0.0, 105.0),
]
outer = (cq.Workplane("XZ").polyline(outer_profile).close()
         .revolve(360, (0, 0, 0), (0, 1, 0)))

# ---------- inner cavity (2.5 mm wall, 5 mm rim at top) ----------
cavity_profile = [
    (0.0, 3.0),
    (34.5, 3.0),     # 3 mm floor
    (34.5, 93.0),
    (32.0, 98.0),    # taper to 5 mm rim thickness
    (32.0, 110.0),
    (0.0, 110.0),
]
cavity = (cq.Workplane("XZ").polyline(cavity_profile).close()
          .revolve(360, (0, 0, 0), (0, 1, 0)))

# ---------- central boss that carries the finger recess ----------
boss = (cq.Workplane("XY")
        .workplane(offset=2.0).circle(12.0)      # 24 mm dia, rooted in floor
        .workplane(offset=39.0).circle(12.0)     # straight up to z = 41
        .workplane(offset=2.0).circle(10.0)      # chamfered crown at z = 43
        .loft(ruled=True))

# ---------- finger recess: 15 mm dia, 40 mm deep from the base ----------
recess = (cq.Workplane("XY")
          .workplane(offset=0.0).circle(8.5)     # lead-in at bottom face
          .workplane(offset=1.5).circle(7.5)
          .workplane(offset=38.5).circle(7.5)    # ceiling at z = 40
          .loft(ruled=True))

result = outer.cut(cavity).union(boss).cut(recess)