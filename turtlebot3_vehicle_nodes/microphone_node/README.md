# Node Description:

This node is used to read the microphone data sent via serial connection by the
data collection RPi on the turtlebot. This node relays this data with ROS
communication in a Float64MultiArray message.

## ROS Communication:

Output Topic Publishing:

- Output Topic: The node publishes Float64MultiArray messages which contain microphone data.

## Example of Launching This Node:
```
cd ~/turtlebot3_ws
colcon build --packages-select turtlebot3_vehicle_nodes
source install/setup.bash
ros2 run turtlebot3_vehicle_nodes microphone_node {output_topic} --display
```