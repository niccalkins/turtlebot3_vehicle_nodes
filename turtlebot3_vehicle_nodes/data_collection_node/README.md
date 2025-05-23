# Node Description:

This node is used to subscribe to active ROS2 topics, collect the data published 
there, and then save to a csv file for documentation. This node subscribes to 
encoder data, cost value data, filter output data, and controller command data to
record time histories of these values of interest. In addition to recording data to
csv files, this node also creates a comments file where the filter configuration, and
control function used for this experiment are all recorded for reference. All files are
saved in a folder marked "Test" and appended with the date and time the experiment was
conducted. The user can select the directory to store these "Test" folders in by editing 
the main launch file.

## ROS Communication:

Input Topic Subscriptions:
- Input Timekeeper Topic: Used to collect Float64 messages which contain timekeeping information to reference.

- Input Encoder Topic: Used to collect Float64Multiarray messages that contain encoder readings which will be saved with a timestamp to a csv file.

- Input Cost Topic: Used to collect Float64MultiArray messages containing cost value data which will be saved with a timestamp to a csv file.

- Input Filter Topic: Used to collect Float64MultiArray messages containing filter value data which will be saved with a timestamp to a csv file.

- Input Control Topic: Used to collect Twist messages which will be parsed to determine velocity (v_x,v_y,v_z) and angular velocity ($\omega$_x,$\omega$_y,$\omega$_z) commands 

- Input Vicon Topic: Optional input used to collect Odometry messages from the vicon system which will be saved locally for documentation

## Example of Launching This Node:

```
cd ~/turtlebot3_ws
colcon build --packages-select turtlebot3_vehicle_nodes
source install/setup.bash
ros2 run turtlebot3_vehicle_nodes data_collection_node {filepath} {rotate_frame_config} {filter_node_config} {control_node_config} {inp_timekeeper_topic} {inp_encoder_topic} {inp_cost_topic} {inp_filter_topic} {inp_control_topic} --collect_vicon_data {inp_vicon_topic} --physical_sensor_information {string_of_sensor_info}
```
