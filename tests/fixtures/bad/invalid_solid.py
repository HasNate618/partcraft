import cadquery as cq

faces = cq.Workplane("XY").box(10, 10, 10).faces().vals()
result = cq.Solid.makeSolid(cq.Shell.makeShell(faces[:-1]))
