# Node Description:

This node is used to read the Vicon data sent via a UDP server/client connection
between the lab's Vicon computer and the turtlebot. This node relays this data with ROS
communication in an Odometry message.

The vicon server script must be installed and run on the lab's vicon computer before starting
an experiment. Please create an object to represent the vehicle based off of the moction
capture markers on the vicon software to and name it "turtlebot_seeker".

## ROS Communication:

Input Topic Subscriptions:

- Input Timekeeper Topic: Used to collect Timekeeper messages which contain timekeeping information to reference.

Output Topic Publishing:

- Output Topic: The node publishes Odometry messages which contain vicon data.

## Launch Command For This Node:

The following terminal command launches this node. This can be put into a launch file to automatically run this node in an experiment.

```
ros2 run turtlebot3_vehicle_nodes vicon_node {input_timekeeper_topic} {output_topic}
```