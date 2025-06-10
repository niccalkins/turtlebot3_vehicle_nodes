#!/bin/bash

# Build the required packages
colcon build --packages-select ros_esc turtlebot3_vehicle_nodes

# Source the ROS setup bash script
source install/setup.bash

# Run the gazebo launch file with requested parameters
ros2 launch turtlebot3_vehicle_nodes light_esc_experiment.launch.xml \
entity_name:='turtlebot3' \
sensor_name:='Photoresistor' \
sensor_datatype:='Resistance' \
sensor_units:='Ohms' \
input_encoder_data_to_filter:='True' \
encoder_publish_rate:=40 \
rotating_frame_init_angular_position:=-90 \
rotate_frame_config_filepath:='~/ros2_ws/src/ros_esc/ros_esc/rotate_frame_node/rotate_frame_config_files/turtlebot_vehicle/turtlebot_bnf_rotation.json' \
filter_config_filepath:='~/ros2_ws/src/ros_esc/ros_esc/filter_node/filter_config_files/turtlebot_vehicle/adaptive_methods/turtlebot_rmsprop_filter_bnf_spinning.json' \
controller_config_filepath:='~/ros2_ws/src/ros_esc/ros_esc/controller_node/controller_config_files/turtlebot_vehicle/adaptive_methods/turtlebot_rmsprop_directional_controller.json' \
data_collection_filepath:='~/turtlebot_rotating_sensor_tests' \
