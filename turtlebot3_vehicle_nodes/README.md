# Nodes Description:

This package contains several ROS2 nodes built to run on a turtlebot for an
experiment. A basic description of these nodes is given here, see the README 
files within each subfolder for more information.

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
a MCC 172 Daqhat. The node relays data from a data collection board,
publishing cost values using ROS communication.

## Photoresistor Readings:

The photoresistor node is responsible for collecting voltage data from
a circuit containing a photoresistor sensor. The node relays data from
a data collection board, publishing cost values using ROS communication.

## Data Collection:

The data collection node is responsible for documenting information from an
active experiment. This node saves encoder value, cost value, filter output,
and controller output data to csv files. This node also generates a text file
where the filter config and controller config used for that experiment are written
out and recorded for reference. These files are all saved in a test folder.
A plotting script is provided for reference.

Note please set the date and time before experiments with the following command:
```
sudo date -s "{Month} {Day} {Hour}:{Min} {Year}"
```
For example
```
sudo date -s "Jan 29 9:53 2025"
```