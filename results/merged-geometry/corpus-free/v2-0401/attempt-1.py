import cadquery as cq

# --- parameters ---------------------------------------------------------
W, D, H = 300.0, 230.0, 80.0   # overall width / depth / height
PT = 8.0                        # top plate thickness
LT = 20.0                       # leg (side panel) thickness
LEG_X = 142.0                   # outer face of leg, measured from centre
LEG_TOP = H - PT                # 72.0

# --- top plate ----------------------------------------------------------
plate = (cq.Workplane("XY")
         .workplane(offset=LEG_TOP)
         .rect(W, D)
         .extrude(PT)
         .edges("|Z").fillet(12.0))

# --- side legs ----------------------------------------------------------
profile = [(-105, LEG_TOP), (105, LEG_TOP), (92, 10), (84, 0),
           (-84, 0), (-92, 10)]

leg = (cq.Workplane("YZ")
       .polyline(profile).close()
       .extrude(LT, both=True)
       .translate((LEG_X - LT / 2.0, 0, 0)))

legs = leg.union(leg.mirror("YZ"))

# --- front retaining lip ------------------------------------------------
lip = (cq.Workplane("XY")
       .workplane(offset=H)
       .center(0, -111)
       .rect(268, 8)
       .extrude(6)
       .edges("|Z").fillet(3.0))

riser = plate.union(legs).union(lip)

# --- cable pass-through slot in the plate ------------------------------
slot = (cq.Workplane("XY")
        .workplane(offset=LEG_TOP - 2.0)
        .center(0, 88)
        .slot2D(70, 16, 0)
        .extrude(PT + 4.0))

riser = riser.cut(slot)

# --- rubber foot pockets on the leg undersides -------------------------
feet = (cq.Workplane("XY")
        .pushPoints([(132, 55), (132, -55), (-132, 55), (-132, -55)])
        .circle(8.0)
        .extrude(1.5))

riser = riser.cut(feet)

result = riser