"""Measurements of the robot, in millimetres. Check these with a ruler.

The outline must include everything that moves with the robot. Lidar readings
from inside it are ignored, because they come from the robot itself.
"""

LENGTH_MM = 220
WIDTH_MM = 180

# How far the centre of the Lidar is in front of the centre of the robot
# (negative if behind) and to the right of it (negative if left).
LIDAR_FORWARD_MM = 0
LIDAR_RIGHT_MM = 0

# The direction the front of the Lidar points: 0 for straight ahead, 90 for
# right, 180 for back, 270 for left.
LIDAR_ANGLE_DEG = 0

STOP_DISTANCE_MM = 200  # gap to keep in the direction of travel
SIDE_MARGIN_MM = 20  # extra width to keep clear on each side
