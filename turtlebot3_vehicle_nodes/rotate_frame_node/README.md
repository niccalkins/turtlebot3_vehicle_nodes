# Node Description:

This node is used with a Parallax Feedback 360 Servo motor mounted
atop a Turtlebot 3 with a rotating sensor frame. This node is responsible 
for controlling the spin of the rotating sensor frame. The user has the freedom 
to alter the parameters of the rotating sensor frame's spinning. The user 
can input a speed in RPM, a spin type, and an envelope to spin within if 
the back and forth spin type is selected.

Note the instant the frame starts to spin is considered the "start time" of an experiment. 
This node records that start time and then publishes the difference between the current 
time and the starting time just like a stopwatch. This node publishes this timekeeping information 
which is used to correlate with any time dependent filters, controllers, or cost functions.

The product page for the Parallax servo motor is given below.

[(https://www.parallax.com/product/parallax-feedback-360-high-speed-servo/)]

The pin description for the command signal is given below. Note this is
accounted for in the pin initialization step.

![Parallax servo pin descriptions](/turtlebot3_vehicle_nodes/pin_descriptions.png)

The control wire is used to send a PWM signal from the onboard Raspberry Pi 
to the servo motor. This PWM signal represents a desired rotation speed of the
motor. Note the motor is bidirectional, it can spin clockwise and counterclockwise.
The PWM signal can be approximately correlated to a rotation speed with the
following chart.

![Parallax servo rotation speed chart](/turtlebot3_vehicle_nodes/rotation_speed_test.png)

## ROS Communication:

Input Topic Subscriptions:

- Input Encoder Topic: Used to collect Float64 messages which contain the angular position of the rotating sensor frame.

Output Topic Publishing:

- Output Topic: The node publishes Float64 messages which contain timekeeping information.

## Example of Launching This Node:

```
cd ~/turtlebot3_ws
colcon build --packages-select turtlebot3_vehicle_nodes
source install/setup.bash
ros2 run turtlebot3_vehicle_nodes rotate_frame_node {input_encoder_topic} {output_timekeeper_topic} {spin_type} --starting_position -90.0 --speed {input_rpm} --envelope {limit_angle_1} {limit_angle_2} --display
```
