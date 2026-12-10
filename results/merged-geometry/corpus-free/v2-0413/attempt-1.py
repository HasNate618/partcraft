import cadquery as cq

def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0)
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))

def wedge(x0, x1):
    # triangular grip rib on the inner face of a vent-clip leg
    return (cq.Workplane("YZ")
            .polyline([(-9.0, 60.0), (-4.0, 89.0), (-9.0, 89.0)])
            .close()
            .extrude(x1 - x0)
            .translate((x0, 0.0, 0.0)))

# Phone back frame: 92 wide x 117 tall, 6 thick, with a 60 x 55 airflow window
plate = box(-46, 46, 0, 6, -2, 115)
window = box(-30, 30, -1, 7, 25, 80)
plate = plate.cut(window)

# Bottom tray: shelf, front retaining lip, and two side arms
shelf = box(-46, 46, 0, 26, -10, 0)
front_lip = box(-46, 46, 20, 26, -2, 16)
left_arm = box(-46, -40, 4, 20, -2, 30)
right_arm = box(40, 46, 4, 20, -2, 30)

# Rear vent clip: top bridge, two flexible back legs, and wedge grip ribs
top_bridge = box(-20, 20, -12, 2, 89, 95)
back_leg_left = box(-20, -5, -11, -8, 55, 95)
back_leg_right = box(5, 20, -11, -8, 55, 95)
grip_left = wedge(-19, -6)
grip_right = wedge(6, 19)

# Cable / charging notch through the centre of the front lip
cable_notch = box(-10, 10, 19, 27, -11, 10)

result = (plate
          .union(shelf)
          .union(front_lip)
          .union(left_arm)
          .union(right_arm)
          .union(top_bridge)
          .union(back_leg_left)
          .union(back_leg_right)
          .union(grip_left)
          .union(grip_right)
          .cut(cable_notch))