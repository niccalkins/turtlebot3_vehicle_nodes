# Node Description:

This node is used with a Parallax Feedback 360 Servo motor mounted atop a Turtlebot 3 with a rotating sensor frame. This node is responsible for controlling the spin of the rotating sensor frame. The user has the freedom to alter the parameters of the rotating sensor frame's spinning in a config file. This config file should describe the velocity of the rotating frame as it spins above the vehicle.

Note the instant the frame starts to spin is considered the "start time" of an experiment. This node records that start time and then publishes this in Timekeeper messages to other ROS nodes. This Timekeeper message is used to correlate with any other time dependent ROS nodes.

The product page for the Parallax servo motor is given below.

[(https://www.parallax.com/product/parallax-feedback-360-high-speed-servo/)]

The pin description for the command signal is given below. Note this is accounted for in the pin initialization step.

![Parallax servo pin descriptions](/turtlebot3_vehicle_nodes/pin_descriptions.png)

The control wire is used to send a PWM signal from the onboard Raspberry Pi to the servo motor. This PWM signal represents a desired rotation speed of the motor. Note the motor is bidirectional, it can spin clockwise and counterclockwise. The PWM signal can be approximately correlated to a rotation speed with the following chart.

![Parallax servo rotation speed chart](/turtlebot3_vehicle_nodes/rotation_speed_test.png)

## ROS Communication:

Input Topic Subscriptions:

- Input Encoder Topic: Used to collect StampedFloat64MultiArray messages which contain the angular position of the rotating sensor frame.

Output Topic Publishing:

- Output Topic: The node publishes Timekeeper messages which contain timekeeping information.

## Launch Command For This Node:

The following terminal command launches this node. This can be put into a launch file to automatically run this node in an experiment.

```
ros2 run turtlebot3_vehicle_nodes rotate_frame_node {input_encoder_topic} {output_timekeeper_topic} {rotate_frame_config}
```
