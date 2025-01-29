# Package Description:

This package contains several ROS2 nodes built to run on a turtlebot for an
experiment. A basic description of these nodes is given here, see the README 
files within each subfolder for more information.

This package contains launch files which start an experiment with this turtlebot.
These following steps are all handled by the xml launch file within this package. 
The launch procedure goes as follows:

1. Launch the turtlebot bringup
2. Launch the ros2 nodes that are necessary for an experiment

![Visualization of the turtlebot vehicle with a rotating sensor frame.](/turtlebot3_rotating_sensor_model.jpg)

## Rotate Sensor Frame:

The rotate frame node is responsible for rotating the sensor frame on the
vehicle. This sends PWM commands to the Parallax Feedback 360 Servo motor which
causes it to rotate. The instant the rotating frame starts to turn is considered
the "start time" of an experiment. This node publishes timekeeping information 
using this start time. This is necessary to sync up any time dependent cost
functions, filters, or controllers.

## Frame Angular Position Readings:

The encoder node is responsible for reading the PWM feedback from the 
Parallax Feedback 360 Servo motor, then publishing the angular position.

## Microphone Readings:

The microphone node is responsible for converting sampled data from a 
Bruel & Kjaer 20kHz Precision Array Type 4958 Microphone connected to
a MCC 172 Daqhat. The node reads the data from the daqhat buffer then 
converts to a decibel readings. These decibel readings are considered
"cost values" in an experiment.


## To Start An Experiment:

```
cd ~/turtlebot3_ws
colcon build --packages-select turtlebot3_vehicle_nodes ros_esc
source install/setup.bash
ros2 launch turtlebot3_vehicle_nodes vehicle.launch.xml
```