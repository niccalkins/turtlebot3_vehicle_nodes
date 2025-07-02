#!/bin/bash

# Navigate to the appropriate directory
cd ~/ros2_ws

# Build the required packages
colcon build --packages-select ros_esc ros_esc_interfaces turtlebot3_vehicle_nodes

# Source the ROS setup bash script
source install/setup.bash

# Run the gazebo launch file with requested parameters
ros2 launch turtlebot3_vehicle_nodes light_esc_experiment.launch.xml \
sensor_name:='Photoresistor' \
sensor_datatype:='Voltage' \
sensor_units:='Volts' \
input_encoder_data_into_filter:='True' \
rotating_frame_init_angular_position:='-90' \
rotate_frame_config_filepath:='/home/pi/ros2_ws/src/turtlebot3_vehicle_nodes/config_files/rotate_frame_config_files/turtlebot_bnf_rotation.json' \
filter_config_filepath:='/home/pi/ros2_ws/src/turtlebot3_vehicle_nodes/config_files/filter_config_files/gesc_rotating_sensor_filter.json' \
controller_config_filepath:='/home/pi/ros2_ws/src/turtlebot3_vehicle_nodes/config_files/controller_config_files/gesc_rotating_sensor_controller.json' \
data_collection_filepath:='~/turtlebot_rotating_sensor_tests'
