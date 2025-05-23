# Node Description:

This node is used to read the photoresistor data sent via serial connection by the
data collection Arduino on the turtlebot. This node relays this data with ROS
communication in a StampedFloat64MultiArray message.

## ROS Communication:

Input Topic Subscriptions:

- Input Timekeeper Topic: Used to collect Timekeeper messages which contain timekeeping information to reference.

Output Topic Publishing:

- Output Topic: The node publishes StampedFloat64MultiArray messages which contain photoresistor data.

## Example of Launching This Node:
```
cd ~/turtlebot3_ws
colcon build --packages-select turtlebot3_vehicle_nodes
source install/setup.bash
ros2 run turtlebot3_vehicle_nodes photoresistor_node {input_timekeeper_topic} {output_topic} {value_of_interest} --display
```