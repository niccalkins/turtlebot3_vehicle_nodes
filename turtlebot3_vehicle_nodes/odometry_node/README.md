# Node Description:

This node is used to obtain an publish odometry data during an experiment.

This odometry data may come from the Turtlebot's built in odom topic, in which case this data is a dead reckoning estimation of the position based on the encoders on the driving Dynamixel servo motors at the bottom of the robot. Note that the position data from this topic is in meters.

This odometry data may also come from the DSIM lab's Vicon motion capture system. In this case, the position data is transmitted via UDP server and client communication over the DSIM Overwatch Wifi network. Note that the position data from this topic is in millimeters. While the position data is fairly reliable, the orientation data used to estimate the vehicle's heading is not very good. This node relays this data with ROS communication in an Odometry message.

The vicon server script must be installed and run on the lab's vicon computer before starting an experiment. Please create an object in the motion capture software to represent the vehicle based off of the moction capture markers on the vicon software to and name it "turtlebot_seeker".

## ROS Communication:

Input Topic Subscriptions:

- Input Timekeeper Topic: Used to collect Timekeeper messages which contain timekeeping information to reference.

- Input Odometry Topic: Used to collect Odometry messagages which contain odometry data to relay if the dead reckoning mode is selected.

Output Topic Publishing:

- Output Topic: The node publishes Odometry messages which contain vicon data.

## Launch Command For This Node:

The following terminal command launches this node. This can be put into a launch file to automatically run this node in an experiment.

```
ros2 run turtlebot3_vehicle_nodes vicon_node {input_timekeeper_topic} {output_topic} --odom_method {odom_method}
```