import cadquery as cq

# ---------------- parameters (mm) ----------------
R_SHEAVE  = 12.0    # sheave outer radius
T_SHEAVE  = 8.0     # sheave thickness (along the wire axis)
R_ROOT    = 9.5     # rope groove root radius
GW_TOP    = 4.5     # groove opening width at the rim
GW_ROOT   = 1.5     # groove width at the root
R_BORE    = 3.0     # sheave centre bore

Z_BOT = -4.0        # bottom of part (sits on the bed)
Z_ARM = 2.5         # bottom of the arm plate (clears the groove)
Z_TOP = 6.5         # top of the arm plate / ring

X_RING    = 24.0    # clip ring centre
R_RIN     = 1.6     # clip bore radius (3.2 dia -> 3 mm wire)
R_ROUT    = 4.4     # clip outer radius
THROAT    = 2.4     # snap gap width at the throat (< wire dia)

# ---------------- sheave ----------------
sheave = cq.Workplane("XY").circle(R_SHEAVE).extrude(T_SHEAVE).translate((0, 0, Z_BOT))

# V groove cut, revolved about the Z axis (profile in the XZ plane)
groove = (cq.Workplane("XZ")
          .moveTo(R_ROOT, -GW_ROOT / 2)
          .lineTo(R_SHEAVE + 1.0, -GW_TOP / 2)
          .lineTo(R_SHEAVE + 1.0,  GW_TOP / 2)
          .lineTo(R_ROOT,  GW_ROOT / 2)
          .close()
          .revolve(360, (0, 0), (0, 1)))
sheave = sheave.cut(groove)

bore = cq.Workplane("XY").circle(R_BORE).extrude(40).translate((0, 0, -20))
sheave = sheave.cut(bore)

# ---------------- arm (bracket from sheave face out to the clip) ----------------
boss = (cq.Workplane("XY").circle(5.0).extrude(Z_TOP - Z_ARM)
        .translate((0, 0, Z_ARM)))
bar = (cq.Workplane("XY")
       .box(X_RING, 2 * R_ROUT, Z_TOP - Z_ARM, centered=(False, True, True))
       .translate((0, 0, (Z_ARM + Z_TOP) / 2)))
endcap = (cq.Workplane("XY").circle(R_ROUT).extrude(Z_TOP - Z_ARM)
          .translate((X_RING, 0, Z_ARM)))

# ---------------- snap clip ring ----------------
ring = (cq.Workplane("XY").circle(R_ROUT).circle(R_RIN)
        .extrude(Z_TOP - Z_BOT).translate((X_RING, 0, Z_BOT)))

# snap gap, opening away from the sheave (points up when hung)
gap = (cq.Workplane("XY")
       .moveTo(X_RING, -THROAT / 2)
       .lineTo(X_RING + R_RIN, -THROAT / 2)
       .lineTo(X_RING + 6.5, -3.2)
       .lineTo(X_RING + 6.5,  3.2)
       .lineTo(X_RING + R_RIN,  THROAT / 2)
       .lineTo(X_RING,  THROAT / 2)
       .close()
       .extrude(20).translate((0, 0, Z_BOT - 5)))

# ---------------- assemble ----------------
result = sheave.union(boss).union(bar).union(endcap).union(ring).cut(gap)