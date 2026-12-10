import cadquery as cq

# ---- parameters (mm) ----
OD = 70.0                 # rim outer diameter
RIM_W = 10.0              # rim radial width
RIM_R_IN = OD / 2 - RIM_W # 25 -> inner radius
RIM_H = 10.0              # rim height
HUB_D = 20.0              # hub diameter
HUB_H = 20.0              # hub height
BORE = 8.4                # square bore across flats (8 mm stem + clearance)
WEB_T = 4.0               # web thickness
RIB_W = 5.0               # spoke width
RIB_H = 8.5               # spoke height
F = 1.0                   # fillet radius

# rim ring (all rim edges filleted)
rim = (cq.Workplane("XY")
       .circle(OD / 2).circle(RIM_R_IN)
       .extrude(RIM_H)
       .edges().fillet(F))

# web disc, pushed 2 mm into the rim so its fillets are buried
web = (cq.Workplane("XY")
       .circle(RIM_R_IN + 2.0)
       .extrude(WEB_T)
       .edges().fillet(F))

# hub, top edge filleted (bottom sits inside the web)
hub = (cq.Workplane("XY")
       .circle(HUB_D / 2).extrude(HUB_H)
       .edges(">Z").fillet(F))

# four straight spokes = two crossing filleted bars, ends buried in rim
bar_len = 2 * RIM_R_IN + 4.0
rib_x = (cq.Workplane("XY")
         .box(bar_len, RIB_W, RIB_H, centered=(True, True, False))
         .edges().fillet(F))
rib_y = (cq.Workplane("XY")
         .box(RIB_W, bar_len, RIB_H, centered=(True, True, False))
         .edges().fillet(F))

wheel = rim.union(web).union(hub).union(rib_x).union(rib_y)

# square bore, straight through
wheel = wheel.cut(cq.Workplane("XY", origin=(0, 0, -1.0))
                  .rect(BORE, BORE).extrude(HUB_H + 3.0))

# square lead-in chamfer at the bore top
lead = (cq.Workplane("XY").workplane(offset=HUB_H - 1.0)
        .rect(BORE, BORE)
        .workplane(offset=1.0).rect(BORE + 1.2, BORE + 1.2)
        .loft())
wheel = wheel.cut(lead)

result = wheel