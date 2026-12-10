import cadquery as cq, inspect
raise Exception("VER=" + cq.__version__ +
                " | fillet: " + str(inspect.signature(cq.Workplane.fillet)) +
                " | edges: " + str(inspect.signature(cq.Workplane.edges)) +
                " | chamfer: " + str(inspect.signature(cq.Workplane.chamfer)))