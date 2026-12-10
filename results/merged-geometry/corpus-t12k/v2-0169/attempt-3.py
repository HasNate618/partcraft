import cadquery as cq

result = (cq.Workplane("XZ")
          .moveTo(0, 0)
          .lineTo(10, 0)
          .lineTo(10, 10)
          .close()
          .extrude(5, both=True))