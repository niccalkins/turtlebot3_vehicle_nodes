# Node Description:

This node is used to read the photoresistor data sent via serial connection by the
data collection Arduino on the turtlebot. This node relays this data with ROS
communication in a Float64MultiArray message.

## ROS Communication:

Output Topic Publishing:

- Output Topic: The node publishes Float64MultiArray messages which contain photoresistor data.

## Example of Launching This Node:
```
cd ~/turtlebot3_ws
colcon build --packages-select turtlebot3_vehicle_nodes
source install/setup.bash
ros2 run turtlebot3_vehicle_nodes photoresistor_node {output_topic} --display
```