import cadquery as cq

# ---------------------------------------------------------------
# Two-tier shoe rack  (one piece, prints upright, no supports)
#   X = width (190)   Y = depth, 0 = front (200)   Z = height (161)
# ---------------------------------------------------------------
W, T, D = 190.0, 6.0, 200.0
hi    = W / 2.0          # 95   outer face of side panels
inner = hi - T           # 89   inner face of side panels

# ---------------- side panels (drawn in YZ, extruded in X) ------
# outer silhouette: front leg top z=126, back leg top z=161
outer = [(0, 0), (D, 0), (D, 161), (0, 126)]

def side_at(x0):
    return (cq.Workplane("YZ")
            .polyline(outer).close().extrude(T)
            .translate((x0, 0, 0)))

left  = side_at(-hi)     # x = -95 .. -89
right = side_at(inner)   # x =  89 ..  95

# open the shoe-storage window in both panels
opening = [(26, 34.3), (174, 52.8), (174, 144.5), (26, 118.6)]
cut_tool = (cq.Workplane("YZ", origin=(-100, 0, 0))
            .polyline(opening).close().extrude(200))

sides = left.union(right).cut(cut_tool)

# ---------------- sloped shelves -------------------------------
# lower shelf : underside 20 -> 45 mm, 4 mm thick
lower = [(0, 20), (D, 45), (D, 49), (0, 24)]
bottom_deck = (cq.Workplane("YZ").polyline(lower).close()
               .extrude(188).translate((-94, 0, 0)))

# upper shelf : underside 122 -> 157 mm, 4 mm thick
upper = [(0, 122), (D, 157), (D, 161), (0, 126)]
top_deck = (cq.Workplane("YZ").polyline(upper).close()
            .extrude(188).translate((-94, 0, 0)))

# ---------------- front toe-stops (keep shoes from sliding off) -
bottom_lip = (cq.Workplane("XY").box(188, 7, 19)
              .translate((0, 3.5, 29.5)))
top_lip    = (cq.Workplane("XY").box(188, 7, 19)
              .translate((0, 3.5, 131.5)))

# ---------------- rear support columns --------------------------
# two vertical columns at the back, floor -> upper shelf.
# They shorten the unsupported print span of both shelves from
# ~178 mm down to ~55 mm, so the shelves bridge cleanly.
posts = None
for x in (-30.0, 30.0):
    p = (cq.Workplane("XY").box(10, 9, 158)
         .translate((x, 194.0, 79.0)))
    posts = p if posts is None else posts.union(p)

# ---------------- assemble --------------------------------------
result = (sides
          .union(bottom_deck)
          .union(top_deck)
          .union(bottom_lip)
          .union(top_lip)
          .union(posts))

# ---------------- slat the shelves (drain slots, less filament) --
for x in (-72.0, -52.0, 52.0, 72.0):
    slot = (cq.Workplane("XY").box(14, 148, 200)
            .translate((x, 102.0, 80.0)))
    result = result.cut(slot)