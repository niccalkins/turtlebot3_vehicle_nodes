# Node Description:

This node is used with a Parallax Feedback 360 Servo motor mounted atop a Turtlebot 3 with a rotating sensor frame. The feedback wire from the servo motor is used to collect angular position readings from the built in rotary absolute encoder. This node publishes the angular position readings from the servo motor in the units of radians. The user has the option to specify the publishing rate of the angular position readings in samples per second. 

The product page for the Parallax servo motor is given below.

[(https://www.parallax.com/product/parallax-feedback-360-high-speed-servo/)]

The pin description for the feedback signal is given below. Note this is accounted for in the pin initialization step.

![Parallax servo pin descriptions](/turtlebot3_vehicle_nodes/pin_descriptions.png)

The feedback wire from the servo carries a PWM signal that can be converted to the angular position of the rotating sensor frame. The angular position can be calculated with the following equation.

![Parallax servo angular position calculation](/turtlebot3_vehicle_nodes/angular_position_calculation.png)

## ROS Communication:

Input Topic Subscriptions:

- Input Timekeeper Topic: Used to collect Timekeeper messages which contain timekeeping information to reference.

Output Topic Publishing:

- Output Topic: The node publishes StampedFloat64MultiArray messages which contain angular position readings in radians.

## Launch Command For This Node:

The following terminal command launches this node. This can be put into a launch file to automatically run this node in an experiment.

```
ros2 run turtlebot3_vehicle_nodes encoder_node {input_timekeeper_topic} {output_topic} --publish_rate {desired_publishing_rate}
```
