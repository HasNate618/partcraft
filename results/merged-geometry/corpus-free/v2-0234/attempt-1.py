import cadquery as cq

# ---- dimensions (mm) -------------------------------------------------
H         = 95.0     # overall height
Z_FLARE   = 88.0     # height where the rim flare begins
R_BOT_OUT = 30.0     # outer base radius
R_FLARE   = 35.0     # outer radius at flare start
R_TOP_OUT = 36.0     # outer radius at rim
R_TOP_IN  = 33.0     # inner radius at rim (3 mm rim land)
R_IN_BOT  = 27.5     # inner floor radius  (wall ~2.5)
Z_FLOOR   = 3.5      # floor thickness


class RadiusZSelector(cq.selectors.Selector):
    """Pick circular edges by radius and height."""
    def __init__(self, radius, z, tol=0.15):
        super().__init__()
        self.radius = radius
        self.z = z
        self.tol = tol

    def filter(self, objs):
        out = []
        for o in objs:
            try:
                if abs(o.Center().z - self.z) < self.tol and \
                   abs(o.radius() - self.radius) < self.tol:
                    out.append(o)
            except Exception:
                continue
        return out


# ---- revolved cup body -----------------------------------------------
cup = (cq.Workplane("XZ")
       .moveTo(0, 0)
       .lineTo(R_BOT_OUT, 0)                 # outer bottom face
       .lineTo(R_FLARE, Z_FLARE)             # tapered outer wall
       .lineTo(R_TOP_OUT, H)                 # flared lip
       .lineTo(R_TOP_IN, H)                  # rim land
       .lineTo(R_IN_BOT, Z_FLOOR)            # tapered inner wall
       .lineTo(0, Z_FLOOR)                   # inner floor
       .close()
       .revolve(360, (0, 0, 0), (0, 1, 0)))

# ---- softening fillets ----------------------------------------------
cup = cup.edges(RadiusZSelector(R_BOT_OUT, 0)).fillet(2.5)        # outer base
cup = cup.edges(RadiusZSelector(R_IN_BOT, Z_FLOOR)).fillet(5.0)   # inner base
cup = cup.edges(RadiusZSelector(R_TOP_OUT, H)).fillet(1.0)        # rim outside
cup = cup.edges(RadiusZSelector(R_TOP_IN, H)).fillet(1.0)         # rim inside

# ---- shallow decorative / grip grooves ------------------------------
for zg in (30.0, 62.0):
    r_out = R_BOT_OUT + (R_FLARE - R_BOT_OUT) * zg / Z_FLARE
    major = r_out + 1.5 - 0.6          # 0.6 mm deep groove
    cutter = (cq.Workplane("XZ")
              .moveTo(major, zg)
              .circle(1.5)
              .revolve(360, (0, 0, 0), (0, 1, 0)))
    cup = cup.cut(cutter)

result = cup