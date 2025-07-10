#!/bin/bash

# Navigate to the appropriate directory
cd ~/ros2_ws

# Build the required packages
colcon build --packages-select ros_esc ros_esc_interfaces turtlebot3_vehicle_nodes

# Source the ROS setup bash script
source install/setup.bash

# Run the gazebo launch file with requested parameters
ros2 launch turtlebot3_vehicle_nodes rotating_frame.launch.xml \
rotating_frame_init_angular_position:='-90' \
rotate_frame_config_filepath:='~/ros2_ws/src/ros_esc/ros_esc/rotate_frame_node/rotate_frame_config_files/turtlebot_vehicle/full_rotation.json' \
