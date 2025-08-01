#!/bin/bash

# Navigate to the appropriate directory
cd ~/ros2_ws

# Build the required packages
colcon build --packages-select ros_esc ros_esc_interfaces turtlebot3_vehicle_nodes

# Source the ROS setup bash script
source install/setup.bash

# Run the gazebo launch file with requested parameters
ros2 launch turtlebot3_vehicle_nodes acoustic_esc_experiment.launch.xml \
sensor_name:='Microphone' \
sensor_datatype:='RMS_SPL' \
sensor_units:='dB' \
input_encoder_data_to_filter:='True' \
odom_method:='dead_reckoning' \
rotating_frame_init_angular_position:='-90' \
rotate_frame_config_filepath:='~/ros2_ws/src/ros_esc/ros_esc/rotate_frame_node/rotate_frame_config_files/turtlebot_vehicle/full_rotation_acoustic.json' \
filter_config_filepath:='~/ros2_ws/src/ros_esc/ros_esc/filter_node/filter_config_files/turtlebot_vehicle/adaptive_methods/adagrad_filter_full_rotation.json' \
controller_config_filepath:='~/ros2_ws/src/ros_esc/ros_esc/controller_node/controller_config_files/turtlebot_vehicle/adaptive_methods/adagrad_controller_full_rotation_acoustic.json' \
data_collection_filepath:='~/turtlebot_rotating_sensor_tests'
