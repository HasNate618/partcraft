import cadquery as cq

# ---- dimensions (mm) ----
BORE_D    = 3.4    # M3 bolt clearance
BODY_OD   = 10.0   # spacer body diameter
FLANGE_OD = 15.0   # flange diameter (bears on the mounting plate)
FLANGE_T  = 1.5    # flange thickness
LENGTH    = 10.0   # overall height (flange face -> motor face)
CH_TOP    = 0.6    # chamfer on top edges (outer + bore lead-in)
CH_BOT    = 0.4    # chamfer on bottom edges

# body + flange
body   = cq.Workplane("XY").circle(BODY_OD / 2).extrude(LENGTH)
flange = cq.Workplane("XY").circle(FLANGE_OD / 2).extrude(FLANGE_T)
spacer = body.union(flange)

# through bore
bore = cq.Workplane("XY").workplane(offset=-1).circle(BORE_D / 2).extrude(LENGTH + 2)
spacer = spacer.cut(bore)

# chamfers: both circular edges of the top and bottom annular faces
spacer = spacer.faces(">Z").edges().chamfer(CH_TOP)
spacer = spacer.faces("<Z").edges().chamfer(CH_BOT)

result = spacer